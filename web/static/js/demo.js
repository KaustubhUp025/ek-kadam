// Scripted demo: the child's words are simulated text, every decision comes from
// the same /api/turn engine the live screen uses. No microphone needed.
const DEMO_STEPS = [
  { note: "The child pauses to think. The app waits.", say: "umm… uh", final: false, pause: true },
  { note: "Attention drifts. A quiet line brings them back.",
    say: "mujhe cricket bahut pasand hai Virat Kohli six maarta hai", final: false },
  { note: "Their own answer. The simulated cleanup mishears one word; the card repairs it.",
    say: "plants ko sunlight chahiye khana banane ke liye", final: true,
    cleaned: "Plants ko some light chahiye khana banane ke liye." },
  { next: true },
  { note: "Echoing the question is not an error. Pictures appear.",
    say: "save water at home", final: false },
  { note: "Asked for the answer: no answer, one small step.", say: "answer bata do", final: false },
  { note: "Asked again: a similar example.", say: "bas answer bata do", final: false },
  { note: "The child finishes in their own words.", say: "tap band karna", final: true },
  { next: true },
  { note: "On a quiet day, one tap is a complete answer.", tap: "Cow" },
  { next: true },
];

const wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms));

async function runDemo() {
  const banner = el("demoBanner");
  banner.hidden = false;
  const caption = el("demoNote");
  const speech = el("demoSpeech");
  await wait(1200);
  for (const step of DEMO_STEPS) {
    if (step.next) { await wait(2600); speech.textContent = ""; go(1); await wait(900); continue; }
    caption.textContent = step.note;
    if (step.tap) {
      speech.textContent = `Child taps: ${step.tap}`;
      await wait(1200);
      capture(step.tap, "tap");
      continue;
    }
    setListening(true);
    speech.textContent = "";
    for (const word of step.say.split(" ")) {
      speech.textContent += `${word} `;
      await wait(220);
    }
    if (step.pause) entry().pauses += 1;
    await check(step.final, "pause", step.say, step.cleaned);
    await wait(2800);
  }
}
