const $ = id => document.getElementById(id);
const steps = [...document.querySelectorAll("#steps li")];
const wait = ms => new Promise(r => setTimeout(r, ms));
let csrf = "";

async function api(path, data) {
  const res = await fetch(path, data && {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-CSRF-Token": csrf },
    body: JSON.stringify(data)
  });
  if (res.status === 401 && path === "/api/chat") show(false);
  const out = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(out.error || (res.status === 429
    ? "Too many requests. Wait a minute." : "Request failed. Reload the page and try again."));
  return out;
}

function show(loggedIn) {
  $("login").hidden = loggedIn;
  $("app").hidden = $("logout").hidden = !loggedIn;
}

function bubble(text, kind) {
  const p = document.createElement("p");
  p.className = "msg " + kind;
  p.textContent = text;            // never innerHTML
  $("chat").append(p);
  p.scrollIntoView({ block: "nearest" });
  return p;
}

const light = i => steps.forEach((s, n) => s.className = n === i ? "on" : n < i ? "done" : "");

async function start() {
  const s = await api("/api/session");
  csrf = s.csrf;
  show(s.logged_in);
}

$("login").onsubmit = async e => {
  e.preventDefault();
  $("error").textContent = "";
  try {
    csrf = (await api("/api/login", { password: $("password").value })).csrf;
    $("password").value = "";
    show(true);
  } catch (err) { $("error").textContent = err.message; }
};

$("logout").onclick = async () => {
  try { await api("/api/logout", {}); location.reload(); }
  catch (err) { $("error").textContent = err.message; }
};

$("ask").onsubmit = async e => {
  e.preventDefault();
  const message = $("message").value.trim();
  if (!message) return;
  $("error").textContent = "";
  $("send").disabled = true;
  bubble(message, "user");
  const dots = bubble("", "bot typing");
  dots.append(...[1, 2, 3].map(() => document.createElement("i")));
  light(0);
  const timer = setTimeout(() => light(1), 500);
  try {
    const out = await api("/api/chat", { message, allow_complete: $("allow").checked });
    clearTimeout(timer);
    for (const name of out.tools) {
      light(2);
      bubble("Tried tool: " + name, "tool");
      await wait(450);
      light(3);
      await wait(350);
    }
    light(4);
    dots.remove();
    bubble(out.reply, "bot");
    $("message").value = "";
  } catch (err) {
    clearTimeout(timer);
    dots.remove();
    light(-1);
    $("error").textContent = err.message;
  }
  $("allow").checked = false;
  $("send").disabled = false;
};

start().catch(() => $("error").textContent = "Cannot reach the server. Is app.py running?");
