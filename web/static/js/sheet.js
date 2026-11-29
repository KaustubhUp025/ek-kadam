// End of session: the child's own words in short lines, then notes for adults.
const key = new URLSearchParams(location.search).has("demo") ? "demoSession" : "session";
const entries = store.get(key, []).filter(Boolean);

function lines(text, size = 6) {
  const words = text.split(/\s+/);
  const out = [];
  for (let i = 0; i < words.length; i += size) out.push(words.slice(i, i + size).join(" "));
  return out;
}

function sum(name) { return entries.reduce((total, e) => total + (e[name] || 0), 0); }

function totals() {
  const voice = entries.filter((e) => e.how === "voice").length;
  const tap = entries.filter((e) => e.how === "tap").length;
  const typed = entries.filter((e) => e.how === "typed").length;
  return `Answers by voice: ${voice} · typed: ${typed} · by tap: ${tap} · gentle redirects: ${sum("redirects")} · `
    + `echoes: ${sum("echoes")} · hints used: ${sum("helps")} · thinking pauses: ${sum("pauses")}`;
}

function summary() {
  const rows = entries.map((e, i) => `${i + 1}. ${e.question}\n   ${e.answer || "(not finished)"}`
    + ` [${e.how === "tap" ? "picked a picture" : e.how || "-"}]`);
  return `Ek Kadam homework\n${rows.join("\n")}\n\n${totals()}`;
}

// The child ticks each answer once it is in the notebook.
function copiedTick(e) {
  const id = `${key}|${e.question}|${e.answer}`;
  const box = make("input", { type: "checkbox", checked: store.get("copied", []).includes(id) });
  box.addEventListener("change", () => {
    const others = store.get("copied", []).filter((item) => item !== id);
    store.set("copied", box.checked ? [...others, id] : others);
  });
  return make("label", { class: "copied noprint" }, box, "Copied into my notebook");
}

function begin() {
  if (!entries.length) {
    el("notebook").append(make("p", {}, "No answers yet. Start a session, or play the tour on the judge page."));
    for (const id of ["print", "copy", "clear"]) el(id).hidden = true;
    return;
  }
  entries.forEach((e, i) => {
    el("notebook").append(make("h2", {}, `${i + 1}. ${e.question}`));
    lines(e.answer || "—").forEach((line) => el("notebook").append(make("p", {}, line)));
    if (e.answer) el("notebook").append(copiedTick(e));
  });
  el("totals").textContent = totals();
  const head = ["#", "Answered by", "Redirects", "Echoes", "Hint rungs", "Pauses", "Fillers heard", "Self-corrections"];
  el("table").append(make("tr", {}, ...head.map((h) => make("th", {}, h))));
  entries.forEach((e, i) => {
    const how = e.how === "tap" ? "picked a picture" : e.how || "not finished";
    const row = [i + 1, how, e.redirects, e.echoes, e.rung, e.pauses, e.fillers, e.selfCorrections];
    el("table").append(make("tr", {}, ...row.map((v) => make("td", {}, String(v)))));
  });
  entries.forEach((e, i) => {
    if (!e.cleaned || !e.heard) return;
    el("diffs").append(make("p", {}, make("b", {}, `${i + 1}. Heard: `), e.heard,
      make("br", {}), make("b", {}, key === "demoSession" ? "Cleaned text (simulated): " : "Wispr: "),
      e.cleaned, make("br", {}), make("b", {}, "Kept: "), e.answer));
  });
  if (!el("diffs").children.length) {
    el("diffs").append(make("p", { class: "muted" },
      "Shown when an answer has both a heard transcript and Wispr text."));
  }
}

el("print").onclick = () => window.print();
el("copy").onclick = async () => {
  try {
    await navigator.clipboard.writeText(summary());
    el("copyStatus").textContent = "Copied. Paste it into WhatsApp.";
  } catch {
    el("copyStatus").textContent = summary();
  }
};
el("clear").onclick = () => { store.remove(key); store.remove("copied"); location.reload(); };
begin();
