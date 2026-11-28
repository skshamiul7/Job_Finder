const main = document.querySelector("main.auth");
const QS = new URLSearchParams(location.search);   // read BEFORE mode() rewrites the address
const VIEWS = {login: "loginForm", signup: "signupForm", forgot: "forgotView"};
const TITLES = {login: "Job Finder - Log in", signup: "Job Finder - Create account", forgot: "Job Finder - Reset password"};
let resetEmail = "", coolTimer = null;

function mode(m){
  Object.entries(VIEWS).forEach(([k, id]) => { $(id).hidden = k !== m; });
  $("authTabs").hidden = m === "forgot";
  document.querySelectorAll("#authTabs button").forEach(b => b.classList.toggle("on", b.dataset.m === m));
  document.title = TITLES[m];
  history.replaceState(null, "", "/" + m);
  document.querySelectorAll(".alert").forEach(a => a.classList.remove("on"));
  if (m === "forgot") stage(1);
}
function stage(n){ $("forgotForm").hidden = n !== 1; $("resetForm").hidden = n !== 2; }

document.querySelectorAll("[data-m]").forEach(el => el.addEventListener("click", e => { e.preventDefault(); mode(el.dataset.m); }));
document.querySelectorAll(".showpw").forEach(b => b.onclick = () => {
  const i = b.parentElement.querySelector("input"); const show = i.type === "password";
  i.type = show ? "text" : "password"; b.textContent = show ? "Hide" : "Show";
});

function showErr(id, msg){ const a = $(id); a.textContent = msg; a.classList.add("on"); }

async function submit(btn, errId, url, payload){
  $(errId).classList.remove("on");
  btn.disabled = true; const label = btn.textContent; btn.textContent = "Please wait...";
  try {
    const r = await api(url, payload);
    if (r._ok) { location.href = r.next || "/"; return; }
    showErr(errId, r.error || "Something went wrong. Please try again.");
  } catch (e) { showErr(errId, "Could not reach the app. Is it still running?"); }
  btn.disabled = false; btn.textContent = label;
}

$("loginForm").addEventListener("submit", e => {
  e.preventDefault();
  const email = $("lEmail").value.trim(), password = $("lPass").value;
  if (!email || !password) return showErr("loginErr", "Please enter your email and password.");
  submit($("loginBtn"), "loginErr", "/api/auth/login", {email, password});
});

$("signupForm").addEventListener("submit", e => {
  e.preventDefault();
  const name = $("sName").value.trim(), email = $("sEmail").value.trim(), password = $("sPass").value, confirm = $("sPass2").value;
  if (!name) return showErr("signupErr", "Please enter your full name.");
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return showErr("signupErr", "Please enter a valid email address.");
  if (password.length < 8) return showErr("signupErr", "Password must be at least 8 characters.");
  if (password !== confirm) return showErr("signupErr", "The two passwords do not match.");
  submit($("signupBtn"), "signupErr", "/api/auth/signup", {name, email, password, confirm});
});

/* ---------- forgot password: email, then code + new password ---------- */
function cooldown(sec){
  clearInterval(coolTimer);
  const b = $("resend"), tick = () => {
    if (sec <= 0) { clearInterval(coolTimer); b.disabled = false; b.textContent = "Send a new code"; return; }
    b.disabled = true; b.textContent = `Send a new code in ${sec}s`; sec--;
  };
  tick(); coolTimer = setInterval(tick, 1000);
}
function codeSent(email, r){
  resetEmail = email;
  $("resetSub").textContent = `We sent a 6-digit code to ${email}. It works for 10 minutes.`;
  const note = $("resetNote");
  if (r.mail === "console") {
    note.textContent = "Email is not set up on this computer yet, so the code was printed in the black window where Job Finder is running. The README explains how to set up email.";
    note.classList.add("on");
  } else note.classList.remove("on");
  $("resetErr").classList.remove("on");
  stage(2); cooldown(60); $("rCode").value = ""; $("rCode").focus();
}
$("forgotForm").addEventListener("submit", async e => {
  e.preventDefault();
  const email = $("fEmail").value.trim();
  if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(email)) return showErr("forgotErr", "Enter the email address you signed up with.");
  $("forgotErr").classList.remove("on");
  const b = $("forgotBtn"); b.disabled = true; b.textContent = "Sending...";
  try {
    const r = await api("/api/auth/forgot", {email});
    if (r._ok) codeSent(email, r); else showErr("forgotErr", r.error || "Could not send the code.");
  } catch (err) { showErr("forgotErr", "Could not reach the app. Is it still running?"); }
  b.disabled = false; b.textContent = "Send code";
});
$("resend").onclick = async () => {
  $("resetErr").classList.remove("on");
  const r = await api("/api/auth/forgot", {email: resetEmail});
  if (r._ok) { codeSent(resetEmail, r); toast("A new code is on its way"); }
  else showErr("resetErr", r.error || "Could not send a new code.");
};
$("otherEmail").onclick = () => { clearInterval(coolTimer); stage(1); $("fEmail").focus(); };
$("rCode").addEventListener("input", e => { e.target.value = e.target.value.replace(/\D/g, "").slice(0, 6); });
$("resetForm").addEventListener("submit", e => {
  e.preventDefault();
  const code = $("rCode").value.trim(), password = $("rPass").value, confirm = $("rPass2").value;
  if (!/^\d{6}$/.test(code)) return showErr("resetErr", "Enter the 6-digit code from the email.");
  if (password.length < 8) return showErr("resetErr", "Password must be at least 8 characters.");
  if (password !== confirm) return showErr("resetErr", "The two passwords do not match.");
  submit($("resetBtn"), "resetErr", "/api/auth/reset", {email: resetEmail, code, new: password, confirm});
});

/* ---------- arriving from sign up or a finished reset ---------- */
mode(VIEWS[main.dataset.mode] ? main.dataset.mode : "login");
const notice = QS.get("registered") === "1" ? "Your account has been created. Please log in to continue."
             : QS.get("reset") === "1" ? "Your password was changed. Log in with the new password." : "";
if (notice) {
  mode("login");
  const ok = $("loginOk"); ok.textContent = notice; ok.classList.add("on");
  if (QS.get("email")) $("lEmail").value = QS.get("email");
  history.replaceState(null, "", "/login");
  $(QS.get("email") ? "lPass" : "lEmail").focus();
}
