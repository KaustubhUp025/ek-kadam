// Shared storage and API helpers. Session data never leaves this browser except
// for the single turn being classified.
const store = {
  get(key, fallback) {
    try { return JSON.parse(localStorage.getItem("ek." + key)) ?? fallback; }
    catch { return fallback; }
  },
  set(key, value) {
    try { localStorage.setItem("ek." + key, JSON.stringify(value)); } catch { /* private mode */ }
  },
  remove(key) { try { localStorage.removeItem("ek." + key); } catch { /* ignore */ } },
};

const defaultSettings = { speaker: "under16", confirmed: false, browserSpeech: false, wispr: false, patience: 4,
  echoPhrases: [], code: "" };
const settings = () => ({ ...defaultSettings, ...store.get("settings", {}) });
const saveSettings = (patch) => store.set("settings", { ...settings(), ...patch });
// Wispr Flow's terms set a minimum age of 16 outside the US, so the child turn may use it only
// after an adult has confirmed who is speaking. The browser's speech service is used for confirmed
// speakers, and in under-16 mode only if the parent has allowed it.
const thirdPartyVoiceAllowed = (s) => s.speaker === "older" && s.confirmed === true;
const childBrowserSpeechAllowed = (s) => s.speaker === "under16" && s.browserSpeech === true;
const hasBrowserSpeech = () => Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);

async function api(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const { code, codeRejected } = settings();
  if (code && !codeRejected) headers["x-access-code"] = code;
  const response = await fetch(path, { ...options, headers });
  if (!response.ok) {
    const body = await response.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${response.status})`);
  }
  return response.json();
}

const postJson = (path, body) => api(path, {
  method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(body),
});

// Picture cards: one drawing per icon key (web/app/cards.py ICONS).
const ICONS = Object.fromEntries(["leaf", "moon", "cloud", "sun", "water", "food", "home", "book",
  "number", "animal", "person", "star"].map((key) => [key, `/static/assets/pictures/${key}.svg`]));

const el = (id) => document.getElementById(id);

function make(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (name.startsWith("on")) node.addEventListener(name.slice(2), value);
    else if (value !== false && value != null) node.setAttribute(name, value === true ? "" : value);
  }
  node.append(...children.filter((c) => c != null));
  return node;
}
