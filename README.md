# Ek Kadam (one step)

A voice-first homework helper for autistic learners of any age doing Indian school homework.
It helps a child start, stay with and finish **their own** answer. It never supplies the answer.

Built for the Scaler × Wispr Flow hackathon, "India Runs on Voice", theme: Inclusive education.

| | |
|---|---|
| **Try it live** | <https://ek-kadam-web-681647512622.europe-west4.run.app> (narrated tour at `/judge`) |
| **Demo video** | 2 min 54 s on YouTube (link in the hackathon submission) |
| **Pitch deck** | [`docs/Ek-Kadam-pitch-deck.pdf`](docs/Ek-Kadam-pitch-deck.pdf) |
| **Run it yourself** | `docker compose up --build`, then <http://localhost:8080> (no keys needed) |

## How it works, in one minute

1. **A parent adds homework by voice.** They read the school diary aloud with Wispr Flow (or
   paste it, or upload a photo). Each question becomes one card, and the parent checks every card.
   The learner only ever sees words a grown-up approved.
2. **The learner answers by speaking, one question at a time.** Every turn is sorted by simple
   rules: thinking, asking for help, repeating the question (echo), drifting off topic, or an answer.
3. **Help never becomes the answer.** Asking for the answer gives one more small step: the key
   words light up, then a similar everyday example, then two choices. A pause never ends a turn.
4. **The learner's own words are kept**, unmarked, to copy into the notebook, and the parent gets a
   session sheet: how each answer came in, hints used, and what was heard next to what Wispr cleaned.

## Quick start (no keys, no model downloads)

```bash
docker compose up --build
```

Open <http://localhost:8080> in Chrome.

## What to try

1. **Open <http://localhost:8080/judge> and press "Play the narrated tour"** (under two minutes,
   with sound). A simulated child pauses, drifts, repeats the question and asks for the answer.
   Every verdict comes from the real rules engine.
2. **Try to make it answer.** Press an example, type, or (in Chrome) say it yourself.
3. **On <http://localhost:8080>**, load a sample, choose who will speak and start a session.
   To speak without the AI service, tick "allow Chrome's speech service" or confirm the 16+ mode.
   Say "answer bata do": you get a hint, never the answer.

## Voices

The tour, the sample questions and the app's fixed replies are spoken with clips made once with
Gemini TTS (`gemini-3.8-flash-tts`) and committed in `web/static/audio/`. The running app calls no
voice service and needs no key. The child's voice in the tour is synthetic and labelled simulated.
It is directed to speak the way the app is built for: a young child's voice, flat and even
pitch, long pauses, and repeated or restarted words where the line has them. These are
patterns some autistic children have, not a portrait of every autistic child. The app's own
voice is slow and calm, and its replies wait a moment after the child stops.
Words without a clip (a parent's own cards) use the browser's voice. To remake the clips after
changing a line: `python tools/make_audio.py --project YOUR_GCP_PROJECT`.

## Who speaks: two modes

[Wispr Flow's terms](https://wisprflow.ai/terms-of-service) (19 August 2026) require users outside
the US to be at least 16, so the app asks who is speaking.

| Mode | Wispr Flow | Child's voice goes to | Without the AI service |
|---|---|---|---|
| **Under-16 safe mode** (default) | Grown-ups only, to read the school diary. Pastes are refused on the child screen | This app's own speech service (Whisper on our Cloud Run GPU) | Tap or type; or, only if the parent ticks it, Chrome speech recognition (audio goes to Google) |
| **16+ or permitted** (needs a ticked confirmation) | The speaker answers with it | Wispr, plus our service or the browser's speech service | Chrome speech recognition |

The app cannot switch Wispr off on the computer, so in safe mode quit Wispr before the child
starts. In Wispr answer mode, press Ctrl + Win + Space to start and again to finish; the pasted
words end the turn. The page's microphone can make Wispr think you are in a meeting: turn off
*Settings → Notetaker → Meeting detection → Automatically detect any call*.

## How a turn is decided

| State | When | What the child sees |
|---|---|---|
| Help request | asks for the answer | one more rung of hints |
| Echo | repeats the question or a known phrase (a halting start that reuses its words is left alone) | picture choices, or a break |
| Answer reached | an attempt is made, right or not | "Answer captured" |
| Off-topic drift | talk unrelated to the card | a quiet pointer back to the question |
| Thinking | silence or fillers | nothing changes |

A bare "stop", "nahi" or "I am tired" is never kept as an answer: it opens pictures or a break.

Questions, hints and choices come only from cards a parent has approved; the one other text is
"I heard: ..." with the child's own words as recognised (recognition can be wrong). The judging
model returns only a state label. Each new question is read aloud (the first may need a tap on Read to me); Mute turns that off.

## What needs the AI service

Without it (the default above) the app uses its rules engine. Voice then needs Chrome's speech
recognition, which sends audio to Google: on in the 16+ mode, and in under-16 mode only if the
parent ticks the box. Photo and PDF reading need the GPU service; pasted or dictated text
still becomes editable cards.

The AI service is optional and private: Qwen 2.5 VL (7B) and faster-whisper `large-v3-turbo` on a
Cloud Run L4 GPU, deployed with `deploy/deploy.sh` (needs your own Google Cloud project, costs
money while running). Only the web service may call it, and AI features need an access code.
It sleeps when unused, so the first request can wait one to two minutes; turns use the rules
engine until it is ready.

### What we have and have not tested

- **First real user:** the builder's brother, an undergraduate with mild autism and ADHD, used it
  to complete one of his university history assignments. The builder has used it end to end too.
  One user and one assignment is a start, not evidence.
- **Real Wispr Flow on Windows:** a parent dictating the school diary, and a 16+ learner asking
  for the answer and then answering, both recorded in the demo video. The voices in the video are
  synthetic (Gemini TTS) played into the microphone, so Wispr's transcription is real.
- **177 automated tests** (rules engine, sample cards, fixed messages, voice clips): `pytest`.
- **Not yet:** a supervised session with an autistic child. Nothing about learning has been
  measured.

Tested with computer-generated voices, not children: speech to text, answer judging (including
Hinglish and Devanagari text) and the merge with Wispr's cleaned text. Photo reading was tried on
three web images: a tilted exam paper was reported unreadable, and worksheets need the parent's
check. Always compare the "What the AI read" box with the page, and fix the answer words on each
card.

## Privacy

Answers are stored only in your browser. In safe mode the child's audio goes to this app's own
service on Google Cloud and is not saved by our code; Wispr Flow and browser speech send audio to
their makers. A parent should agree before any child uses voice. This is a prototype: it has no
verifiable parental consent step, which India's data protection law will require before a real
launch. The session sheet is a record
of how the child worked, not an assessment or diagnosis.

## Credits

- Fonts: Lexend, Atkinson Hyperlegible, Baloo 2 and Noto Sans Devanagari, all under the SIL Open
  Font License (see `web/static/assets/fonts/README.txt`).
- Icons and picture cards are drawn in this project's own SVG.
- Design rules and the research behind them: `DESIGN.md`.

## Tests

```bash
pip install -r web/requirements.txt pytest
pytest
```
