const FIELDS = ["full_name","phone","location","headline","summary","education","experience","linkedin","github","website"];
let AV = "";          // URL of the current profile picture, or "" when there is none
let INITIAL = "?";    // letter shown when there is no picture

function msg(id, text, ok){ const a = $(id); a.textContent = text; a.className = "alert on " + (ok ? "ok" : "err"); }

/* ---------- profile picture ---------- */
function drawAvatar(){
  $("bigAv").innerHTML = AV ? `<img src="${esc(AV)}" alt="Profile picture">` : esc(INITIAL);
  const h = $("avatarBtn");                                   // small avatar in the header
  if (h) h.innerHTML = AV ? `<img src="${esc(AV)}" alt="">` : esc(INITIAL);
  $("avatarDel").hidden = !AV;
}
function avMsg(text, ok){
  msg("avMsg", text, ok);
  clearTimeout(avMsg._t); avMsg._t = setTimeout(() => $("avMsg").classList.remove("on"), 3500);
}
/* centre-crop to a square and shrink to 400x400, so uploads stay small */
function squareJpeg(file, size = 400){
  return new Promise((resolve, reject) => {
    const url = URL.createObjectURL(file), img = new Image();
    img.onload = () => {
      const s = Math.min(img.width, img.height), c = document.createElement("canvas");
      c.width = c.height = size;
      c.getContext("2d").drawImage(img, (img.width - s) / 2, (img.height - s) / 2, s, s, 0, 0, size, size);
      URL.revokeObjectURL(url);
      c.toBlob(b => b ? resolve(b) : reject(new Error("convert")), "image/jpeg", 0.9);
    };
    img.onerror = () => { URL.revokeObjectURL(url); reject(new Error("load")); };
    img.src = url;
  });
}
$("avatarBtn2").onclick = () => $("avatarFile").click();
$("avatarFile").onchange = async e => {
  const f = e.target.files[0]; e.target.value = "";
  if (!f) return;
  if (!/^image\/(jpeg|png|webp)$/.test(f.type)) return avMsg("Please choose a JPG, PNG or WebP image.", false);
  if (f.size > 15 * 1024 * 1024) return avMsg("That picture is too large. Pick one under 15 MB.", false);
  $("avatarBtn2").disabled = true;
  try {
    const blob = await squareJpeg(f);
    const fd = new FormData(); fd.append("avatar", blob, "avatar.jpg");
    const res = await fetch("/api/profile/avatar", {method: "POST", body: fd});
    if (res.status === 401) { location.href = "/login"; return; }
    const r = await res.json();
    if (!res.ok) throw new Error(r.error || "upload");
    AV = r.avatar; drawAvatar(); avMsg("Photo changed.", true);
  } catch (err) {
    avMsg(err.message && !["load", "convert", "upload"].includes(err.message) ? err.message
          : "Could not use that picture. Try a different JPG or PNG.", false);
  }
  $("avatarBtn2").disabled = false;
};
$("avatarDel").onclick = async () => {
  if (!confirm("Remove your photo?")) return;
  const r = await api("/api/profile/avatar/remove", {});
  if (r._ok) { AV = ""; drawAvatar(); avMsg("Photo removed.", true); }
};

/* ---------- profile data ---------- */
function paint(p){
  const name = p.profile.full_name || p.email.split("@")[0];
  INITIAL = (name[0] || "?").toUpperCase(); AV = p.avatar || "";
  $("pName").textContent = name;
  $("pHead").textContent = p.profile.headline || "";
  $("pEmail").textContent = p.email;
  $("pSince").textContent = p.member_since || "-";
  $("pCv").innerHTML = p.cv ? `${esc(p.cv.filename)}<br><a href="/api/cv/file">Download</a>` : "No CV uploaded yet";
  $("cApplied").textContent = p.counts.applied || 0;
  $("cSaved").textContent = p.counts.saved || 0;
  $("cNew").textContent = p.counts.new || 0;
  drawAvatar();
}

async function init(){
  const p = await api("/api/profile");
  FIELDS.forEach(f => { $(f).value = p.profile[f] || ""; });
  paint(p);
}

$("profForm").addEventListener("submit", async e => {
  e.preventDefault();
  const data = {}; FIELDS.forEach(f => data[f] = $(f).value.trim());
  if (!data.full_name) return msg("profMsg", "Full name cannot be empty.", false);
  $("profBtn").disabled = true;
  const r = await api("/api/profile", data);
  $("profBtn").disabled = false;
  if (r._ok) { msg("profMsg", "Changes saved.", true); toast("Changes saved"); init(); }
  else msg("profMsg", r.error || "Could not save your profile.", false);
});

$("pwForm").addEventListener("submit", async e => {
  e.preventDefault();
  const current = $("curPw").value, nw = $("newPw").value, confirm = $("newPw2").value;
  if (!current || !nw) return msg("pwMsg", "Please fill in all password fields.", false);
  if (nw.length < 8) return msg("pwMsg", "New password must be at least 8 characters.", false);
  if (nw !== confirm) return msg("pwMsg", "The two new passwords do not match.", false);
  $("pwBtn").disabled = true;
  const r = await api("/api/auth/password", {current, new: nw, confirm});
  $("pwBtn").disabled = false;
  if (r._ok) { msg("pwMsg", "Password changed.", true); e.target.reset(); }
  else msg("pwMsg", r.error || "Could not update the password.", false);
});

init();
