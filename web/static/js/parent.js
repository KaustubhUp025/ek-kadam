// Parent setup: bring homework in, check the cards, hand over.
let deck = store.get("deck", []);

const list = (value) => value.split(",").map((s) => s.trim()).filter(Boolean);

function persist() { store.set("deck", deck); }

function field(labelText, value, onChange, multiline = false) {
  const input = make(multiline ? "textarea" : "input", multiline ? { rows: 2 } : { type: "text" });
  input.value = value;
  input.addEventListener("change", () => onChange(input.value.trim()));
  return make("label", {}, labelText, input);
}

function edited(card) {
  card.parent_approved = false;
  persist();
  renderCards();
}

function cardEditor(card, number) {
  const ladder = card.scaffolding_ladder;
  const warnings = make("div", {});
  postJson("/api/check", { card }).then(({ warnings: found }) => {
    found.forEach((w) => warnings.append(make("p", { class: "note" }, w)));
  }).catch(() => {});
  const approve = make("input", { type: "checkbox", checked: card.parent_approved });
  approve.addEventListener("change", () => { card.parent_approved = approve.checked; persist(); });

  return make("div", { class: "panel" },
    make("div", { class: "row between" },
      make("b", {}, `Card ${number + 1} · ${card.subject}`),
      make("button", { type: "button", onclick: () => { deck.splice(number, 1); persist(); renderCards(); } }, "Remove")),
    field("Question", card.question_literal, (v) => { card.question_literal = v; edited(card); }, true),
    make("div", { class: "grid2" },
      field("Picture choices (up to 3, comma separated)", card.tap_choices.map((c) => c.label).join(", "),
        (v) => {
          card.tap_choices = list(v).slice(0, 3).map((label) =>
            card.tap_choices.find((c) => c.label === label) || { label, icon: "star" });
          edited(card);
        }),
      // Each line is one idea the answer must contain; any word on that line counts for it.
      field("Words that show an answer (comma separated, one line per idea)",
        card.concept_rubric.required.map((group) => group.join(", ")).join("\n"),
        (v) => {
          card.concept_rubric.required = v.split("\n").map(list).filter((g) => g.length).slice(0, 5);
          edited(card);
        }, true),
      field("Similar example (second hint, must not give the answer)", ladder.rung_2_similar_example,
        (v) => { ladder.rung_2_similar_example = v; edited(card); }, true),
      field("Last hint: 2 choices to narrow to", ladder.rung_3_narrow_choices.join(", "),
        (v) => { ladder.rung_3_narrow_choices = list(v).slice(0, 2); edited(card); })),
    warnings,
    make("label", {}, approve, " I have checked this card"));
}

function renderCards() {
  el("noCards").hidden = deck.length > 0;
  el("approveAll").hidden = !deck.length;
  el("cards").textContent = "";
  deck.forEach((card, i) => el("cards").append(cardEditor(card, i)));
}

function setDeck(cards, message) {
  deck = cards;
  persist();
  renderCards();
  el("ingestStatus").textContent = message;
}

async function compile(request) {
  el("ingestStatus").textContent = "Making cards… a sleeping AI can take a minute or two to wake.";
  try {
    const result = await request();
    const messages = {
      model: "Cards made by the AI. Please check each one.",
      page: "The AI's questions were not on your page, so these cards copy the page's own " +
        "words. Add picture choices and answer words if you want them.",
      rules: "Cards made without AI: add picture choices and answer words if you want them.",
    };
    const dropped = result.dropped
      ? ` Left out ${result.dropped} card(s) that did not match the page.` : "";
    if (!result.cards.length) {
      el("ingestStatus").textContent = "No questions found in that text. Your cards are unchanged.";
      return;
    }
    setDeck(result.cards, messages[result.engine] + dropped);
    // Show what was read from a photo, so a parent can spot a wrong reading.
    el("readBox").hidden = !result.transcript?.length;
    el("readText").textContent = (result.transcript || []).join("\n");
  } catch (error) {
    el("ingestStatus").textContent = error.message;
  }
}

function readEchoPhrases() {
  return el("echo").value.split("\n").map((line) => {
    const [phrase, action] = line.split("=").map((s) => s.trim());
    return phrase ? { phrase, action: action === "break" ? "break" : "choices" } : null;
  }).filter(Boolean);
}

let aiState = "";
let statusTimer;
let sentCode = "";

function keepSettings() {
  el("patienceValue").textContent = el("patience").value;
  const speaker = el("older").checked ? "older" : "under16";
  el("confirmed").disabled = speaker !== "older";
  if (speaker !== "older") el("confirmed").checked = false;
  const allowed = thirdPartyVoiceAllowed({ speaker, confirmed: el("confirmed").checked });
  el("wispr").disabled = !allowed;
  if (!allowed) el("wispr").checked = false;
  el("browserSpeech").disabled = speaker === "older";
  saveSettings({ browserSpeech: el("browserSpeech").checked,
    patience: Number(el("patience").value), speaker,
    confirmed: el("confirmed").checked, wispr: el("wispr").checked,
    echoPhrases: readEchoPhrases(), code: el("code").value });
  voiceNote();
}

// Can the child speak? Ours when ready; Chrome's only where the parent has allowed it.
function voiceReady() {
  const current = settings();
  if (aiState === "ready" || (thirdPartyVoiceAllowed(current) && current.wispr)) return true;
  return hasBrowserSpeech()
    && (thirdPartyVoiceAllowed(current) || childBrowserSpeechAllowed(current));
}

function voiceNote() {
  el("startSession").textContent = voiceReady() ? "Start session" : "Start with tap and type";
  const show = el("under16").checked && aiState && aiState !== "ready";
  el("voiceNote").hidden = !show;
  if (!show) return;
  const why = aiState === "waking" ? "Our speech service is waking up. Wait for “AI ready”."
    : aiState === "unreachable" ? "The app server did not answer. Trying again."
    : settings().codeRejected ? "That access code was not accepted."
      : aiState === "locked" ? "To use our speech service, enter the access code under More settings."
        : "Our speech service is not set up here.";
  if (el("browserSpeech").checked && !hasBrowserSpeech()) {
    el("voiceNote").textContent = `${why} This browser has no speech service; use Chrome.`;
    return;
  }
  el("voiceNote").textContent = el("browserSpeech").checked
    ? `${why} Until it is ready, Chrome's speech service is used (audio goes to Google).`
    : `${why} The learner cannot speak yet.`;
}

async function showStatus() {
  clearTimeout(statusTimer);
  const words = { ready: "AI ready", waking: "AI waking up…", locked: "AI needs an access code",
    not_configured: "AI not configured · offline mode" };
  try {
    const status = await api("/api/status");
    el("aiStatus").textContent = words[status.ai];
    aiState = status.ai;
    if (status.ai === "locked" && settings().code) saveSettings({ codeRejected: true });
    voiceNote();
    el("codeRow").hidden = !(status.needs_code || status.ai === "locked");
    if (status.ai === "waking") statusTimer = setTimeout(showStatus, 10000);
  } catch (error) {
    aiState = "unreachable";
    el("aiStatus").textContent = error.message || "Server not reachable";
    voiceNote();
    statusTimer = setTimeout(showStatus, 15000);
  }
}

async function begin() {
  const current = settings();
  el("patience").value = current.patience;
  el(current.speaker === "older" ? "older" : "under16").checked = true;
  el("confirmed").checked = current.confirmed;
  el("wispr").checked = current.wispr;
  el("browserSpeech").checked = current.browserSpeech;
  el("code").value = current.code;
  sentCode = current.code;
  el("echo").value = current.echoPhrases
    .map((p) => (p.action === "break" ? `${p.phrase} = break` : p.phrase)).join("\n");
  el("shortcut").textContent = shortcutName();
  keepSettings();
  ["patience", "under16", "older", "confirmed", "browserSpeech", "wispr", "echo"].forEach((id) => el(id).addEventListener("input", keepSettings));
  // Not on every keystroke: half-typed codes would count as wrong guesses.
  const useCode = () => {
    if (el("code").value === sentCode) return;   // paste and change both fire
    sentCode = el("code").value;
    saveSettings({ codeRejected: false });
    keepSettings();
    showStatus();
  };
  el("code").addEventListener("change", useCode);
  el("code").addEventListener("paste", () => setTimeout(useCode, 0));

  watchForPaste(el("wisprTest"), () => {
    if (!thirdPartyVoiceAllowed(settings())) {
      el("wisprResult").textContent =
        "✓ Wispr works for you. In under-16 safe mode, quit Wispr before the learner starts.";
      return;
    }
    el("wisprResult").textContent = "✓ Text arrived. Wispr answer mode is on.";
    el("wispr").checked = true;
    keepSettings();
  });

  el("dictate").onclick = () => {
    el("text").focus();
    el("ingestStatus").textContent =
      `Press ${shortcutName()}, read the questions (“Question 1, …”), press it again, then Make cards.`;
  };
  el("compile").onclick = () => compile(() => postJson("/api/compile/text", { text: el("text").value }));
  el("file").onchange = () => {
    if (!el("file").files.length) return;
    const body = new FormData();
    body.append("file", el("file").files[0]);
    compile(() => api("/api/compile/file", { method: "POST", body }));
  };
  el("approveAll").onclick = () => { deck.forEach((c) => { c.parent_approved = true; }); persist(); renderCards(); };
  el("wordlist").onclick = async () => {
    const words = [...new Set(deck.flatMap((c) => c.ncert_keywords))].join(", ");
    if (!words) { el("wordStatus").textContent = "Add homework first."; return; }
    try { await navigator.clipboard.writeText(words); el("wordStatus").textContent = `Copied: ${words}`; }
    catch { el("wordStatus").textContent = words; }
  };
  el("startSession").onclick = () => {
    if (!deck.length) el("startStatus").textContent = "Add homework or load a sample first.";
    else if (deck.some((c) => !c.parent_approved)) el("startStatus").textContent = "Please check and approve every card first.";
    else if (el("older").checked && !el("confirmed").checked) {
      el("startStatus").textContent = "Tick the age or permission box, or choose under-16 safe mode.";
    } else {
      // The button already says "Start with tap and type" when voice is not ready: one press.
      keepSettings();
      store.remove("session");
      location.href = "/child";
    }
  };

  renderCards();
  el("lastSheet").hidden = !store.get("session", []).length;
  showStatus();
  const samples = await api("/api/samples");
  samples.forEach((sample) => el("samples").append(make("button", {
    // Age belongs to the learner, not the homework: say so, never switch the mode for them.
    type: "button", onclick: () => setDeck(sample.cards, `Loaded: ${sample.title}`
      + (sample.id === "nios-secondary" && el("under16").checked
        ? ". This sample is for older learners. If the learner is 16 or older, choose 16+ under “Who will speak the answers?”" : "")),
  }, `Load ${sample.title}`)));
}

window.addEventListener("DOMContentLoaded", begin);
