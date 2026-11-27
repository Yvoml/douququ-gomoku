/* 用户认证前端：token 存 localStorage，请求自动附带。 */
let _authMode = "login";   // login / register

function authToken() { return localStorage.getItem("dq_token") || ""; }
function authHeaders() {
  const h = { "Content-Type": "application/json" };
  if (authToken()) h["Authorization"] = "Bearer " + authToken();
  return h;
}

function openAuth() {
  document.getElementById("auth-mask").style.display = "flex";
  setAuthMode(_authMode);
}
function closeAuth() { document.getElementById("auth-mask").style.display = "none"; }

function switchAuthMode() { setAuthMode(_authMode === "login" ? "register" : "login"); }

function setAuthMode(m) {
  _authMode = m;
  document.getElementById("auth-title").textContent = m === "login" ? "用户登录" : "新用户注册";
  document.getElementById("auth-submit").textContent = m === "login" ? "登录" : "注册并登录";
  document.getElementById("auth-msg").textContent = "";
}

async function doAuth() {
  const username = document.getElementById("auth-username").value.trim();
  const password = document.getElementById("auth-password").value;
  const msg = document.getElementById("auth-msg");
  if (!username || !password) { msg.textContent = "请输入用户名和密码"; return; }
  try {
    const r = await fetch(`/api/auth/${_authMode}`, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ username, password }),
    });
    const d = await r.json();
    if (!r.ok) { msg.textContent = d.error || "操作失败"; return; }
    localStorage.setItem("dq_token", d.user.token);
    localStorage.setItem("dq_username", d.user.username);
    closeAuth();
    refreshUserBox();
    toast(_authMode === "login" ? `欢迎回来，${d.user.username}` : `注册成功，欢迎 ${d.user.username}`);
    if (typeof renderConsole === "function") renderConsole();
  } catch (e) { msg.textContent = "网络错误：" + e.message; }
}
document.getElementById("auth-submit").addEventListener("click", doAuth);

async function logout() {
  try { await fetch("/api/auth/logout", { method: "POST", headers: authHeaders() }); } catch (e) {}
  localStorage.removeItem("dq_token");
  localStorage.removeItem("dq_username");
  refreshUserBox();
  toast("已退出登录");
  if (typeof renderConsole === "function") renderConsole();
}

function refreshUserBox() {
  const name = localStorage.getItem("dq_username");
  const box = document.getElementById("user-box");
  if (name) {
    document.getElementById("user-name").textContent = "👤 " + name;
    document.getElementById("btn-user").textContent = "退出";
    document.getElementById("btn-user").onclick = logout;
    document.getElementById("btn-user").classList.add("logged-in");
  } else {
    document.getElementById("user-name").textContent = "未登录";
    document.getElementById("btn-user").textContent = "登录 / 注册";
    document.getElementById("btn-user").onclick = openAuth;
    document.getElementById("btn-user").classList.remove("logged-in");
  }
}
refreshUserBox();

/* 登录后创建的对局自动归属当前用户：拦截全局 api() */
(() => {
  const raw = window.api;
  if (!raw) return;
  window.api = function (url, opt = {}) {
    opt.headers = Object.assign(authHeaders(), opt.headers || {});
    return raw(url, opt);
  };
})();
