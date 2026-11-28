const $ = id => document.getElementById(id);
const esc = s => String(s ?? "").replace(/[&<>"']/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const safeUrl = u => /^https?:\/\//i.test(u) ? u : "#";

/* JSON helper. GET when no body, POST otherwise. A 401 sends you back to the login page. */
async function api(url, body){
  const opt = body === undefined ? {} :
    {method: "POST", headers: {"Content-Type": "application/json"}, body: JSON.stringify(body)};
  const r = await fetch(url, opt);
  if (r.status === 401 && !location.pathname.startsWith("/login") && !location.pathname.startsWith("/signup")) {
    location.href = "/login"; throw new Error("login required");
  }
  let d = {}; try { d = await r.json(); } catch (e) {}
  d._ok = r.ok; d._status = r.status;
  return d;
}

function toast(m){
  const t = $("toast"); if(!t) return;
  t.textContent = m; t.classList.add("on");
  clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove("on"), 2800);
}

/* account menu */
(function(){
  const b = $("avatarBtn"), m = $("menu"); if(!b) return;
  b.onclick = e => { e.stopPropagation(); m.classList.toggle("on"); };
  document.addEventListener("click", e => { if(!m.contains(e.target)) m.classList.remove("on"); });
  $("logoutBtn").onclick = async () => { await api("/api/auth/logout", {}); location.href = "/login"; };
})();

/* light / dark button: remembers the choice in this browser and, when logged in, on the account */
(function(){
  const btn = $("themeBtn"); if (!btn) return;
  const root = document.documentElement, mq = matchMedia("(prefers-color-scheme: dark)");
  const current = () => root.dataset.theme || (mq.matches ? "dark" : "light");
  function paint(){
    const now = current(), to = now === "dark" ? "light" : "dark";
    btn.dataset.now = now;
    btn.setAttribute("aria-label", `Switch to ${to} mode`); btn.title = `Switch to ${to} mode`;
    const l = btn.querySelector(".lbl"); if (l) l.textContent = to === "dark" ? "Dark" : "Light";
  }
  btn.onclick = () => {
    const to = current() === "dark" ? "light" : "dark";
    root.dataset.theme = to;
    try { localStorage.setItem("jf-theme", to); } catch (e) {}
    paint();
    if ($("avatarBtn")) api("/api/settings", {theme: to}).catch(() => {});
  };
  if (mq.addEventListener) mq.addEventListener("change", paint);
  paint();
})();
