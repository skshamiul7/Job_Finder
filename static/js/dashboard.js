/* Jobs page: compact search bar, suggested titles, slim progress, results.
   Nothing relies on the Enter or comma KEY events (phone keyboards often send neither). Text is also taken from the 'input' event,
   from the Add buttons, and from whatever is still in the boxes when Search Jobs is tapped. */
let S = {}, JOBS = [], TAB = "new", timer = null, DISMISSED = false, SEARCHING = false, USER_SEARCH = false;
let JOB_OFFSET = 0, JOB_TOTAL = 0, JOB_UNFILTERED_TOTAL = 0, JOB_HAS_MORE = false, JOB_LOAD_SEQ = 0, JOB_LOADING_MORE = false;
let RECS = {titles: [], summary: {}, has_cv: false, has_profile: false, dismissed: 0}, CV = null;
const MAX_TITLES = 10, STRIP_MAX = 6;
const REDUCED = matchMedia("(prefers-reduced-motion: reduce)").matches;
const plural = (n, w) => `${n} ${w}${n === 1 ? "" : "s"}`;
const icon = (id) => `<svg class="ic" aria-hidden="true"><use href="#i-${id}"/></svg>`;

/* ---------- saving ---------- */
let saveT;
const payload = () => ({keywords: S.keywords, cv_skills: S.cv_skills, location: S.location, pages: S.pages, sources: S.sources, legacy_keywords: S.legacy_keywords});
const save = () => { clearTimeout(saveT); saveT = setTimeout(() => api("/api/settings", payload()), 350); };

/* ---------- editable lists (job titles, skills) ---------- */
const have = (arr, t) => arr.some(x => x.toLowerCase() === t.toLowerCase());
function addMany(arr, parts, onChange){
  let n = 0;
  (Array.isArray(parts) ? parts : String(parts).split(/[,;\n]/)).forEach(p => {
    p = p.replace(/\s+/g, " ").trim().slice(0, 80);
    if (p && !have(arr, p)) { arr.push(p); n++; }
  });
  if (n) onChange();
  return n;
}
function drawTags(el, arr, onChange){
  el.innerHTML = arr.map((x, i) =>
    `<span class="tag"><span class="tx" title="${esc(x)}">${esc(x)}</span><button type="button" data-i="${i}" aria-label="Remove ${esc(x)}">${icon("x")}</button></span>`).join("");
  el.querySelectorAll("button").forEach(b => b.onclick = () => { arr.splice(+b.dataset.i, 1); onChange(); });
}
function typeahead({input, list, fetcher, onPick}){
  let items = [], idx = -1, seq = 0, t = null, closeT = null;
  const close = () => { clearTimeout(closeT); list.style.visibility = ""; list.hidden = true; list.innerHTML = ""; input.setAttribute("aria-expanded", "false"); idx = -1; items = []; };
  const mark = i => {
    idx = i;
    [...list.children].forEach((li, n) => li.classList.toggle("on", n === i));
    if (i >= 0) { list.children[i].scrollIntoView({block: "nearest"}); input.setAttribute("aria-activedescendant", list.children[i].id); }
  };
  const pick = i => { onPick(items[i].title); input.value = ""; close(); };
  async function refresh(){
    const q = input.value.trim(); if (!q) return close();
    const mine = ++seq; let res = [];
    try { res = await fetcher(q); } catch (e) {}
    if (mine !== seq || input.value.trim() !== q) return;
    items = res; if (!items.length) return close();
    list.innerHTML = items.map((x, i) => `<li role="option" id="${list.id}-${i}" data-i="${i}"><span>${esc(x.title)}</span>` +
      (x.cv ? "<small>from your CV</small>" : x.field ? `<small class="fld">${esc(x.field)}</small>` : "") + "</li>").join("");
    clearTimeout(closeT); list.style.visibility = ""; list.hidden = false; input.setAttribute("aria-expanded", "true"); idx = -1;
  }
  input.addEventListener("input", () => { clearTimeout(t); t = setTimeout(refresh, 120); });
  input.addEventListener("keydown", e => {
    const open = !list.hidden;
    if (e.key === "ArrowDown" && open) { e.preventDefault(); mark((idx + 1) % items.length); }
    else if (e.key === "ArrowUp" && open) { e.preventDefault(); mark((idx - 1 + items.length) % items.length); }
    else if (e.key === "Escape") close();
    else if (e.key === "Enter" && open && idx >= 0) { e.preventDefault(); e.stopImmediatePropagation(); pick(idx); }
  });
  list.addEventListener("pointerdown", e => { const li = e.target.closest("li"); if (li) { e.preventDefault(); pick(+li.dataset.i); } });
  document.addEventListener("pointerdown", e => {
    if (e.target.closest(".entry") || list.hidden) return;
    list.style.visibility = "hidden";                         // hide now, but keep the space until the tap has finished,
    clearTimeout(closeT); closeT = setTimeout(close, 400);    // otherwise the button under the finger moves and the tap is lost
  });
  return {close};
}
function wireEntry({box, input, addBtn, getArr, onChange}){
  const commit = () => { const v = input.value; input.value = ""; return addMany(getArr(), v, onChange); };
  addBtn.addEventListener("click", () => { if (input.value.trim()) commit(); input.focus(); });
  box.addEventListener("click", e => { if (!e.target.closest("button")) input.focus(); });
  input.addEventListener("input", () => {                       // a phone keyboard delivers "," as text, not as a key press
    if (/[,;\n]/.test(input.value)) {
      const parts = input.value.split(/[,;\n]/), rest = parts.pop();
      input.value = rest; addMany(getArr(), parts, onChange);
    }
  });
  input.addEventListener("keydown", e => { if (e.key === "Enter" && input.value.trim()) { e.preventDefault(); commit(); } });
  return {commit};
}
function drawLists(){
  drawTags($("titleTags"), S.keywords, changed);
  drawTags($("skillTags"), S.cv_skills, changed);
  $("skillCount").textContent = S.cv_skills.length;
  renderRecs();
}
function changed(){ drawLists(); save(); }

const titleEntry = wireEntry({box: $("titleBox"), input: $("titleIn"), addBtn: $("titleAdd"), getArr: () => S.keywords, onChange: changed});
const skillEntry = wireEntry({box: $("skillBox"), input: $("skillIn"), addBtn: $("skillAdd"), getArr: () => S.cv_skills, onChange: changed});
typeahead({input: $("titleIn"), list: $("titleList"), fetcher: async q => (await api("/api/titles?q=" + encodeURIComponent(q))).titles || [],
           onPick: t => addMany(S.keywords, [t], changed)});
typeahead({input: $("skillIn"), list: $("skillList"), fetcher: async q => (await api("/api/skills?q=" + encodeURIComponent(q))).titles || [],
           onPick: t => addMany(S.cv_skills, [t], changed)});
$("loc").addEventListener("input", e => { S.location = e.target.value; save(); });
$("pages").addEventListener("input", e => { S.pages = +e.target.value || 1; save(); });

/* ---------- small disclosure buttons ---------- */
function toggle(btn, panel, onOpen){
  btn.addEventListener("click", () => {
    const open = btn.getAttribute("aria-expanded") !== "true";
    btn.setAttribute("aria-expanded", String(open)); panel.hidden = !open;
    if (open && onOpen) onOpen();
  });
}
toggle($("skillsToggle"), $("skillsPanel"), () => $("skillIn").focus());
toggle($("sitesToggle"), $("sitesPanel"));
toggle($("recToggle"), $("recBody"), () => $("recToggleT").textContent = "Hide reasons");
$("recToggle").addEventListener("click", () => { if ($("recBody").hidden) $("recToggleT").textContent = "Show reasons"; });
$("moreFilters").addEventListener("click", () => {
  const open = $("filters").classList.toggle("open"); $("moreFilters").setAttribute("aria-expanded", String(open));
});

/* ---------- sites ---------- */
function drawSites(){
  $("sources").innerHTML = S.sources.map((s, i) => `
    <div class="site">
      <label><input type="checkbox" data-i="${i}" ${s.enabled ? "checked" : ""}>
        <span class="nm">${esc(s.name)}<small>${esc(s.url.replace(/^https?:\/\//, ""))}</small></span></label>
      ${["bdjobs", "linkedin"].includes(s.type) ? "" : `<button class="linkbtn" type="button" data-del="${i}">Remove</button>`}
    </div>`).join("");
  $("sources").querySelectorAll("input[type=checkbox]").forEach(c => c.onchange = () => { S.sources[+c.dataset.i].enabled = c.checked; countSites(); save(); });
  $("sources").querySelectorAll("[data-del]").forEach(b => b.onclick = () => { S.sources.splice(+b.dataset.del, 1); drawSites(); save(); });
  const cur = $("fSrc").value;
  $("fSrc").innerHTML = '<option value="">All sites</option>' + S.sources.map(s => `<option>${esc(s.name)}</option>`).join("");
  $("fSrc").value = cur; countSites();
}
function countSites(){ $("siteCount").textContent = `${S.sources.filter(s => s.enabled).length} of ${S.sources.length}`; }
$("nsAdd").onclick = () => {
  const name = $("nsName").value.trim(), url = $("nsUrl").value.trim();
  if (!name || !/^https?:\/\//i.test(url)) return toast("Enter a name and an address that starts with https://");
  S.sources.push({id: name.toLowerCase().replace(/[^a-z0-9]+/g, "-"), name, type: "generic", url,
    render: $("nsRender").checked, filter: $("nsFilter").checked, link_pattern: $("nsPat").value.trim(), enabled: true});
  ["nsName", "nsUrl", "nsPat"].forEach(i => $(i).value = "");
  drawSites(); save(); toast(name + " added");
};

/* ---------- CV and recommended job titles ---------- */
function cvNote(text){ $("cvNote").textContent = text; }
function drawCv(cv){
  CV = cv;
  if (!cv) {
    $("cvBox").innerHTML = `<label class="btn sm" for="cvFile">${icon("upload")}Upload CV (PDF)</label>`;
    cvNote("Your CV is saved in your account. It is used to suggest job titles and to fill in your skills");
    renderRecs(); return;
  }
  $("cvBox").innerHTML = `<div class="cvfile"><b title="${esc(cv.filename)}">${esc(cv.filename)}</b>
    <span>Saved ${esc(shortDate(cv.uploaded_at))}, ${Math.max(1, Math.round(cv.size / 1024))} KB</span>
    <div class="more"><a class="linkbtn" href="/api/cv/file">Download</a><label class="linkbtn" for="cvFile">Replace</label>
    <button class="linkbtn" id="cvDel" type="button">Remove</button></div></div>`;
  $("cvDel").onclick = async () => {
    if (!confirm("Remove your CV from your account? Your skills list stays.")) return;
    await api("/api/cv/remove", {}); drawCv(null); await loadRecs(); toast("CV removed");
  };
  cvNote(`${plural(S.cv_skills.length, "skill")} in your list`);
  renderRecs();
}
$("cvFile").onchange = async e => {
  const f = e.target.files[0]; e.target.value = ""; if (!f) return;
  cvNote("Reading " + f.name + "...");
  const fd = new FormData(); fd.append("cv", f);
  try {
    const res = await fetch("/api/cv", {method: "POST", body: fd});
    if (res.status === 401) { location.href = "/login"; return; }
    const r = await res.json();
    if (!res.ok) { cvNote(r.error || "Could not read that PDF"); toast(r.error || "Could not read that PDF"); return; }
    S.cv_skills = r.skills;
    drawLists(); drawCv(r.cv); await loadRecs();
    if (r.warning) { cvNote(r.warning); toast(r.warning); } else toast("CV saved. Recommendations updated");
  } catch (err) { cvNote("Could not read that PDF"); }
};
async function loadRecs(){
  const r = await api("/api/recommendations");
  RECS = {titles: r.titles || [], summary: r.summary || {}, has_cv: !!r.has_cv, has_profile: !!r.has_profile, dismissed: r.dismissed || 0};
  renderRecs();
}
function renderRecs(){
  const all = RECS.titles, open = all.filter(r => !have(S.keywords, r.title)), sum = RECS.summary || {};
  const hasAny = RECS.has_cv || RECS.has_profile;
  $("recStrip").innerHTML = open.slice(0, STRIP_MAX).map(r =>
    `<button type="button" class="sug" data-add="${esc(r.title)}" title="${esc(r.why)}">${icon("plus")}${esc(r.title)}</button>`).join("");
  $("recAll").hidden = !open.length;
  $("recToggle").hidden = !(all.length || RECS.dismissed || RECS.has_cv);
  $("recEmpty").hidden = hasAny || all.length > 0;
  if (!$("recEmpty").hidden) $("recBody").hidden = true;

  const s = $("recSummary"), src = RECS.has_cv ? "CV" : "profile";
  if (sum.fields && sum.fields.length) {
    const lvl = {fresher: "fresher or entry level", junior: "junior", mid: "mid level", senior: "senior"}[sum.level] || "";
    s.hidden = false; s.textContent = `Understood from your ${src}: ${[sum.education, lvl, sum.fields.join(" and ")].filter(Boolean).join(", ")}`;
  } else s.hidden = true;

  $("recList").innerHTML = all.length ? all.map(r => {
    const added = have(S.keywords, r.title);
    return `<article class="rec${added ? " added" : ""}">
      <div class="rec-top"><h4>${esc(r.title)}</h4><div class="rec-acts">${added ? `<span class="added-l">${icon("check")}Added</span>`
        : `<button type="button" class="btn sm" data-add="${esc(r.title)}">Add</button>`}
        <button type="button" class="icon-btn" data-rm="${esc(r.title)}" title="Remove this suggestion" aria-label="Remove ${esc(r.title)}">${icon("x")}</button></div></div>
      <p class="why"><b>Reason:</b> ${esc(r.why)}</p>
      ${r.skills && r.skills.length ? `<p class="rskills">${esc(r.skills.join(", "))}</p>` : ""}</article>`;
  }).join("") : `<p class="note">${RECS.dismissed ? "You removed all the suggestions" : "We could not suggest job titles from this. Type any job title in the search box above"}</p>`;
  $("recBar").hidden = !(all.length || RECS.dismissed);
  $("recRestore").hidden = !RECS.dismissed;

  const lg = $("legacy");
  if (S.legacy_keywords && S.legacy_keywords.length) {
    lg.hidden = false;
    lg.innerHTML = `<p>Earlier versions added five job titles to every account (${esc(S.legacy_keywords.join(", "))}). They were cleared so you only see titles that fit you</p>
      <button class="linkbtn key" type="button" id="lgRestore">Put them back</button> <button class="linkbtn" type="button" id="lgDrop">Hide this note</button>`;
    $("lgRestore").onclick = () => { addMany(S.keywords, S.legacy_keywords.slice(), changed); S.legacy_keywords = []; save(); renderRecs(); };
    $("lgDrop").onclick = () => { S.legacy_keywords = []; save(); renderRecs(); };
  } else lg.hidden = true;
}
$("recs").addEventListener("click", e => {
  const add = e.target.closest("[data-add]"), rm = e.target.closest("[data-rm]");
  if (add) addMany(S.keywords, [add.dataset.add], changed);
  if (rm) {
    const title = rm.dataset.rm;
    RECS.titles = RECS.titles.filter(r => r.title !== title); RECS.dismissed++; renderRecs();
    api("/api/recommendations/dismiss", {title});
  }
});
$("recAll").onclick = () => {
  const room = Math.max(0, MAX_TITLES - S.keywords.length);
  const todo = RECS.titles.filter(r => !have(S.keywords, r.title));
  const n = addMany(S.keywords, todo.slice(0, room).map(r => r.title), changed);
  if (!room) toast(`You already have ${MAX_TITLES} job titles, the most one search uses`);
  else if (todo.length > room) toast(`${plural(n, "job title")} added, up to ${MAX_TITLES} per search`);
  else if (n) toast(`${plural(n, "job title")} added`);
};
$("recRefresh").onclick = async () => { await loadRecs(); toast("Recommendations refreshed"); };
$("recRestore").onclick = async () => { await api("/api/recommendations/restore", {}); await loadRecs(); };

/* ---------- searching ---------- */
function showMsg(text){ const m = $("searchMsg"); m.textContent = text; m.hidden = !text; }
function setBusy(on){
  SEARCHING = on;
  const b = $("searchBtn");
  b.disabled = on; b.setAttribute("aria-busy", String(on));
  b.textContent = on ? "Searching..." : "Search Jobs";
}
$("searchForm").addEventListener("submit", async e => {
  e.preventDefault();                                           // never reload the page
  if (SEARCHING) return;                                        // one search at a time
  titleEntry.commit(); skillEntry.commit();                     // text still sitting in the boxes counts
  S.location = $("loc").value.trim();
  if (!S.keywords.length && !S.cv_skills.length) {
    showMsg("Enter a job title or at least one skill to search"); $("titleIn").focus(); return;
  }
  showMsg(""); setBusy(true); DISMISSED = false; USER_SEARCH = true;
  drawLists();
  try {
    const r = await api("/api/search", {titles: S.keywords, skills: S.cv_skills, location: S.location});
    if (r.error) { showMsg(r.error); setBusy(false); return; }
    if (r.started === false && r.msg) toast(r.msg);
  } catch (err) { showMsg("Could not start the search. Is Job Finder still running?"); setBusy(false); return; }
  poll();
  $("prog").classList.add("on");
});
$("progX").onclick = () => { DISMISSED = true; $("prog").classList.remove("on"); };

const SITE_STATE = {waiting: "Waiting", running: "Searching", failed: "Failed", empty: "Nothing found"};
function renderProg(st){
  if (DISMISSED && st.done) return;
  const total = st.total || 0, running = st.sites.some(x => x.status === "running");
  const pct = st.done ? 100 : total ? Math.min(98, Math.round((st.finished + (running ? 0.5 : 0)) / total * 100)) : 3;
  $("prog").classList.add("on");
  $("prog").classList.toggle("compact", !!(st.done && st.sites.length && st.sites.every(s => s.status === "done")));   // all fine: one slim line
  $("progT").textContent = st.done ? "Search finished" : "Searching";
  $("progS").textContent = st.done ? `${plural(st.added, "new job")} from ${plural(total, "site")}`
    : `${st.finished} of ${total || "?"} sites checked, ${plural(st.added, "new job")} so far`;
  $("progB").style.transform = `scaleX(${pct / 100})`;
  $("progX").hidden = !st.done;
  $("progSites").innerHTML = st.sites.map(s => {
    const label = s.status === "done" ? `${s.found} found` : SITE_STATE[s.status];
    return `<li class="${s.status}" title="${esc(s.error || "")}"><span>${esc(s.name)}</span><span class="st">${esc(label)}</span></li>`;
  }).join("");
  const L = $("progL"); L.textContent = (st.log || []).join("\n"); L.scrollTop = L.scrollHeight;
}
function poll(){
  clearInterval(timer);
  const tick = async () => {
    const st = await api("/api/search/status");
    if (st.running && !SEARCHING) setBusy(true);
    renderProg(st);
    if (st.done) {
      clearInterval(timer); setBusy(false); await load();
      if (st.total) toast(plural(st.added, "new job") + " found");
      if (USER_SEARCH && st.total) {
        USER_SEARCH = false;
        if ($("results").getBoundingClientRect().top > innerHeight * 0.55)       // only scroll if the results are not already in view
          $("results").scrollIntoView({behavior: REDUCED ? "auto" : "smooth", block: "start"});
      }
    }
  };
  tick(); timer = setInterval(tick, 1200);
}

/* ---------- results ---------- */
const TABS = [["new", "New"], ["saved", "Saved"], ["applied", "Applied"], ["ignored", "Ignored"]];
const EMPTY = {
  new: ["No new jobs", "Search above with any job title or skill. Matching jobs appear here, best match first"],
  saved: ["Nothing saved", "Use Save on a job you want to come back to"],
  applied: ["No applications yet", "Mark a job as applied and it gets stamped here"],
  ignored: ["Nothing ignored", "Jobs you ignore leave the New list and wait here"],
};
async function load(){
  return loadJobs(true);
}
async function loadJobs(reset){
  if (!reset && JOB_LOADING_MORE) return;
  if (!reset) JOB_LOADING_MORE = true;
  const seq = ++JOB_LOAD_SEQ, offset = reset ? 0 : JOB_OFFSET;
  const params = new URLSearchParams({
    status: TAB, limit: "100", offset: String(offset),
    q: $("q").value.trim(), source: $("fSrc").value, min_score: $("fMin").value, sort: $("fSort").value
  });
  try {
    const [page, counts] = await Promise.all([api("/api/jobs?" + params), api("/api/counts")]);
    if (seq !== JOB_LOAD_SEQ) return;
    if (!page._ok || !counts._ok) {
      toast(page.error || counts.error || "Could not load jobs. Please try again.");
      return;
    }
    if (!Array.isArray(page.jobs) || typeof page.total !== "number") {
      toast("The server returned an invalid jobs response.");
      return;
    }
    const rows = page.jobs;
    JOBS = reset ? rows : JOBS.concat(rows);
    JOB_TOTAL = Number(page.total) || 0;
    JOB_UNFILTERED_TOTAL = Number(counts[TAB]) || 0;
    JOB_OFFSET = offset + rows.length;
    JOB_HAS_MORE = !!page.has_more;
    $("tabs").innerHTML = TABS.map(([k, l]) =>
      `<button type="button" data-t="${k}" class="${k === TAB ? "on" : ""}">${l}<span>${counts[k] || 0}</span></button>`).join("");
    $("tabs").querySelectorAll("button").forEach(b => b.onclick = () => { TAB = b.dataset.t; load(); });
    draw();
  } finally {
    if (!reset) JOB_LOADING_MORE = false;
  }
}
function parseDate(s){ return new Date(String(s).includes(" ") ? String(s).replace(" ", "T") : s); }
function shortDate(s){ const d = parseDate(s); return isNaN(d) ? String(s) : d.toLocaleDateString(undefined, {day: "numeric", month: "short"}); }
function longDate(s){ const d = parseDate(s); return isNaN(d) ? String(s) : d.toLocaleDateString(undefined, {day: "numeric", month: "short", year: "numeric"}); }
function deadline(s){
  if (!s) return null;
  const d = parseDate(s);
  if (isNaN(d)) return {text: "Deadline " + s, soon: false};
  const days = Math.ceil((d - new Date()) / 86400000);
  if (days < 0) return {text: "Closed " + shortDate(s), soon: false};
  if (days === 0) return {text: "Closes today", soon: true};
  if (days <= 3) return {text: `Closes in ${plural(days, "day")}`, soon: true};
  return {text: "Closes " + shortDate(s), soon: false};
}
const stampHtml = (when, fresh) => `<div class="stamp${fresh ? " fresh" : ""}">Applied<small>${esc(longDate(when))}</small></div>`;
/* jobs found by older versions carry a longer sentence: drop the repeated notice that only the title was available */
const compactWhy = w => (w || "").replace(/;?\s*Only the title was available[^;]*/i, "").replace(/^;\s*/, "").trim();

function draw(){
  if (!JOBS.length) {
    const [h, p] = JOB_TOTAL || JOB_UNFILTERED_TOTAL
      ? ["No jobs match those filters", "Clear the filter or lower the match to see more"] : EMPTY[TAB];
    $("jobs").innerHTML = `<div class="empty"><h4>${h}</h4><p>${p}</p></div>`;
    return;
  }
  const btn = (m, label, key) => `<button class="linkbtn${key ? " key" : ""}" type="button" data-m="${m}">${label}</button>`;
  $("jobs").innerHTML = JOBS.map(j => {
    const tier = j.score >= 60 ? "hi" : j.score >= 35 ? "" : "lo";
    const url = esc(safeUrl(j.url)), dl = deadline(j.deadline), why = compactWhy(j.why);
    const apply = `<a class="btn primary sm" href="${url}" target="_blank" rel="noopener noreferrer">Apply</a>`;
    let acts;
    if (j.status === "applied")
      acts = (j.applied_at ? stampHtml(j.applied_at) : "") +
        `<div class="more"><a class="linkbtn" href="${url}" target="_blank" rel="noopener noreferrer">View job</a>${btn("saved", "Move to saved")}${btn("new", "Undo")}</div>`;
    else if (j.status === "new")
      acts = apply + `<div class="more">${btn("applied", "Mark applied", true)}${btn("saved", "Save")}${btn("ignored", "Ignore")}</div>`;
    else if (j.status === "saved")
      acts = apply + `<div class="more">${btn("applied", "Mark applied", true)}${btn("new", "Unsave")}</div>`;
    else acts = apply + `<div class="more">${btn("new", "Bring back")}</div>`;
    return `<article class="job" data-id="${j.id}">
      <div class="score ${tier}" title="Match score"><b>${j.score}</b><small>match</small></div>
      <div class="info">
        <h4>${esc(j.title)}</h4>
        <div class="who">${j.company ? `<b>${esc(j.company)}</b>` : ""}${j.location ? `<span>${esc(j.location)}</span>` : ""}</div>
        ${j.dup_applied ? `<p class="note">You already applied to this job on another site</p>` : ""}
        ${why ? `<p class="jwhy" title="Tap to read all"><b>Why:</b> ${esc(why)}</p>` : ""}
        <div class="meta"><span>${esc(j.source)}</span>${j.posted ? `<span>Posted ${esc(shortDate(j.posted))}</span>` : ""}${dl ? `<span class="${dl.soon ? "soon" : ""}">${esc(dl.text)}</span>` : ""}</div>
      </div>
      <div class="acts">${acts}</div>
    </article>`;
  }).join("") + (JOB_HAS_MORE
    ? `<div class="foot"><button class="linkbtn" id="loadMoreJobs" type="button">Load more (${JOB_OFFSET} of ${JOB_TOTAL})</button></div>`
    : "");
  const loadMore = $("loadMoreJobs");
  if (loadMore) loadMore.onclick = () => loadJobs(false);
  $("jobs").querySelectorAll(".jwhy").forEach(p => p.onclick = () => p.classList.toggle("open"));
  $("jobs").querySelectorAll("[data-m]").forEach(b => b.onclick = async () => {
    const m = b.dataset.m, row = b.closest(".job");
    await api("/api/jobs/" + row.dataset.id, {status: m});
    if (m === "applied") {                                       // the stamp lands on the row, then the row moves to Applied
      row.querySelector(".acts").innerHTML = stampHtml(new Date().toISOString(), true);
      toast("Marked as applied");
      setTimeout(load, REDUCED ? 0 : 900);
    } else load();
  });
}
let filterTimer;
$("q").addEventListener("input", () => { clearTimeout(filterTimer); filterTimer = setTimeout(load, 250); });
["fSrc", "fMin", "fSort"].forEach(i => $(i).addEventListener("change", load));
$("clearBtn").onclick = async () => {
  if (confirm("Delete all jobs in New? Saved and applied jobs are kept.")) { await api("/api/clear", {}); load(); }
};

/* ---------- start ---------- */
(async function init(){
  S = await api("/api/settings"); delete S.theme; delete S.dismissed;   // the theme button and the Remove buttons save those themselves
  $("pages").value = S.pages; $("loc").value = S.location || "";
  drawLists(); drawSites();
  drawCv((await api("/api/cv")).cv);
  loadRecs(); load();
  const st = await api("/api/search/status");
  if (st.running) { setBusy(true); poll(); }
})();
