---
name: Ek Kadam
description: Plain by default. Labelled steps, calm colours, and nothing that moves by itself.
colors:
  bg: "#f7f7f4"
  surface: "#ffffff"
  ink: "#1c2529"
  ink-soft: "#4a565b"
  line: "#d5d9d3"
  action: "#2e6560"
  done-bg: "#ddebdf"
  done-ink: "#1f5130"
  now-bg: "#fbebc8"
  now-ink: "#5c3d05"
  now-line: "#a86f0c"
typography:
  display: { fontFamily: "Lexend", fontWeight: 600, lineHeight: 1.25, letterSpacing: "-0.01em" }
  body: { fontFamily: "Lexend", fontSize: "1.0625rem", fontWeight: 400, lineHeight: 1.6 }
rounded: { s: "10px", m: "14px", l: "20px", pill: "999px" }
spacing: { 1: "4px", 2: "8px", 3: "12px", 4: "16px", 5: "24px", 6: "32px", 7: "48px", 8: "72px" }
---

# Ek Kadam design system

Ek Kadam ("one step") is a voice homework helper for autistic learners of any age. Its design
follows the published guidance below. No autistic person has reviewed this design yet.
Values live in `web/static/tokens.css`.

## Overview

One question at a time, and one step at a time. Every step is a tile with an icon, a number,
a word and a status word (Done, Now, Next). Pages are dark text on a warm off-white, with no
textures, illustrations behind text, or scenery.

## What the design rests on

| Rule | Source | Strength |
|---|---|---|
| No textured backgrounds, moving images or decoration; icons with words; display choices | [Raymaker et al. 2019](https://doi.org/10.1089/aut.2018.0020), co-designed with autistic adults | Strongest web evidence found; one site, US adults |
| User control of movement; nothing flashing or moving unexpectedly; no time limits | [W3C, Making Content Usable](https://www.w3.org/TR/coga-usable/) | Expert consensus |
| Plain, literal wording | Kalandadze et al. 2018 meta-analysis (figurative language is harder for many autistic people) | Moderate; read as a summary |
| Very saturated colour avoided | [Jiang and Liu 2025](https://doi.org/10.1007/s10803-025-07100-7), eye tracking, 34 children aged 6 to 16 | Small, not replicated |
| Busy pages avoided | [Eye-tracking study](https://doi.org/10.1007/s10209-020-00708-9), 19 autistic adults | Small |

We found no evidence that realistic 3D scenery or water calms autistic people on a screen, so
the app has none. Research notes: `research_notes/inclusive_education/autism_design/` in the
project folder (not in this repository).

## Colors

| Role | Tokens | Use |
|---|---|---|
| Page and surfaces | `bg`, `surface`, `sunk`, `line` | Structure |
| Text | `ink`, `ink-soft` | AA contrast or better on every surface |
| Action | `action`, `action-deep`, `action-soft` | Buttons and links; one action colour only |
| Done | `done-bg`, `done-ink` | Finished steps, always with the word "Done" |
| Now | `now-bg`, `now-ink`, `now-line` | The current step, with an outline and the word "Now" |

There is no red "wrong" state: an answer is never marked.

## Typography

- Lexend for headings and text (on trial; its reading benefit is not proven). The previous pair,
  Baloo 2 headings and Atkinson Hyperlegible text, stays available as `:root.type-classic`.
- Noto Sans Devanagari for Hindi in both.
- Headings 600, never heavier. Body 17px, line height 1.6. Step numbers use tabular figures.

## Layout

- Widths: `--page-narrow` (setup, learner screen, sheet), `--page-wide` (judge page).
- Step rails run across on wide screens and down on screens under 600px.
- The learner screen keeps every control in the same place from question to question.

## Elevation & Depth

One soft shadow (`--shadow-1`) for surfaces on the page. Nothing else has depth.

## Shapes

Buttons and tiles `--radius-s` to `--radius-m`, panels `--radius-l`, tags and chips pills.

## Components

| Category | Component | Rule |
|---|---|---|
| Navigation | Step rail (`.rail`) | Icon, number, word, status tag. Used for the homework steps, the setup path and the tour |
| Indicator | Status tag (`.tag`) | Done, Now or Next as a word, never colour alone |
| Indicator | Question tiles (`/child`) | Number plus Done, Now or Next |
| Indicator | Voice bar (`.voicebar`) | Follows the speaker's microphone level; hidden by Freeze motion |
| Display | Decision list (`#path`) | Numbered rules in engine order; the rule that decided says Now |
| Display | Notebook (`.ruled`) | Ruled lines only where a learner copies writing |
| Action | Button, primary button | One primary per view; at least 44px tall |

## Motion

Nothing moves by itself. Three things may move, each only after something happens:

1. the "Now" outline when a step changes (250ms ease-out);
2. the decision list lighting in order after a press;
3. the voice bar while someone speaks.

Freeze motion (remembered across reloads) and the system's reduced-motion setting stop all of it.
Small studies suggest visual voice feedback can help some autistic children; it has not been
tested in this app.

## Content

Plain, literal words. Name the action on the control ("Try it yourself", "Play the tour (sound)").
Say when sound will play. Address the learner as "you"; say "the learner" to adults. Never praise
or grade an answer. Claim only what was tested.

## Do's and Don'ts

Do: use tokens; keep one standout action; test at 1366x768 and 400px; keep words next to icons.

Don't: add scenery, textures or ambient animation; load anything from another site; use red for
an answer; add streaks, scores or timers.

## Governance

A new component or token must be reusable, carry no business logic and follow the motion rule.
Change `tokens.css` and this file together. Fonts and their licences are listed in
`web/static/assets/fonts/README.txt`.
