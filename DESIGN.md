---
name: Ek Kadam
description: A pond with stepping stones. Calm for the child, alive for the adults.
colors:
  water-900: "#0b3a43"
  water-700: "#12636a"
  water-500: "#23918f"
  water-200: "#bce5df"
  water-50: "#ecf8f6"
  marigold-500: "#f6b22e"
  marigold-100: "#ffefc6"
  lotus-500: "#ee6f86"
  leaf-500: "#4c9a66"
  stone-400: "#c3b49a"
  surface: "#ffffff"
  ink: "#0e2a33"
  ink-soft: "#3d5a63"
typography:
  display: { fontFamily: "Baloo 2", fontWeight: 800, lineHeight: 1.08 }
  title: { fontFamily: "Baloo 2", fontSize: "1.6rem", fontWeight: 800 }
  body: { fontFamily: "Atkinson Hyperlegible", fontSize: "1.0625rem", lineHeight: 1.55 }
rounded: { s: "12px", m: "18px", l: "28px", pill: "999px" }
spacing: { 1: "4px", 2: "8px", 3: "12px", 4: "16px", 5: "24px", 6: "32px", 7: "48px", 8: "72px" }
---

# Ek Kadam design system

Structure follows the SBB design system (foundations, components, templates, governance);
method follows Impeccable. Values live in `web/static/tokens.css`.

## Overview

"Ek kadam" means one step. The product is a pond: water holds the page, stones mark progress
and decisions, a marigold light is "where we are now".

Two tiers share the same tokens:

| | Showcase (`/`, `/judge`) | Calm (`/child`) |
|---|---|---|
| Visitor | An adult deciding or setting up | An autistic child working |
| Depth | Real 3D pond | CSS stones, no WebGL |
| Motion | Continuous, pausable | Only after an action or state change |
| Large saturated fields | Yes (deep water) | No |

## Colors

| Role | Token | Use |
|---|---|---|
| Water | `water-900` to `water-50` | Structure, primary actions, done |
| Marigold | `marigold-*` | Now, chosen, decided, gentle notes |
| Lotus | `lotus-*` | Flowers and the notebook margin only. Never an error colour |
| Leaf | `leaf-500` | Lily pads |
| Stone | `stone-*` | Not yet reached |
| Ink | `ink`, `ink-soft` | Text; WCAG AA on every surface it sits on |

There is no red "wrong" state: an answer is never marked.

## Typography

Baloo 2 (Latin and Devanagari) for headings, questions and captured answers. Atkinson
Hyperlegible for everything read or pressed. Both self-hosted, OFL. The child's question is
`--text-2xl`; body text never drops below `--text-s`.

## Layout

- Widths: `--page-narrow` (setup, child, sheet), `--page-wide` (judge). Text measure `--measure`.
- Spacing on a 4px base. Tight inside a group, generous between groups.
- Child screen: positions never move between questions.
- Breakpoints: 860px (judge stacks), 720px (header stacks), 480px (phone).

## Elevation & Depth

- `--shadow-1` surfaces, `--shadow-2` heroes. Soft, offset, never a glow.
- `--shade` is the soft second shadow under a stone.
- Pressable things have a solid lower edge (`--edge`) and sink 3px when pressed, like a pebble.
- Stones have a darker lower edge; the current one sits higher.

## Shapes

Buttons are pills, surfaces `--radius-l`, fields `--radius-s`, progress and decision marks
`--radius-stone`.

## Components

| Category | Component | Rule |
|---|---|---|
| Action | Button, primary button, mic | One primary per view. At least 44px |
| Container | Panel, question card, statement | Never a card inside a card |
| Display | Notebook (ruled), table, trail | Ruled lines only where a child copies writing |
| Form | Text, textarea, choice, drop zone | Visible label; drop zone lifts its arrow on drag |
| Indicator | Progress stones, verdict, note, pill | State is also said in words or shape, not colour alone |
| Navigation | Top bar, setup path | The setup path is a real sequence, so it may be numbered |
| Navigation | Tour bar (`judge-tour.css`) | Fixed to the bottom while the narrated tour plays; caption, Pause, Skip, Close. The path pond shrinks and names only the deciding rule |
| Brand | Logo, wordmark, pond | The pond is decoration plus a picture of the decision |
| Signature | Decision pond (`js/pond.js`) | One stone per engine rule, in engine order; the light stops at the rule that decided. The text list is the record |

## Motion

| Token | Use |
|---|---|
| `--dur-1` 120ms | Press |
| `--dur-2` 220ms | State change |
| `--dur-3` 450ms | Something appears |
| `--dur-4` 600ms | A stone settles |

Easing is `--ease-out`. No bounce, elastic, flashing or countdowns.

Child screen: the current stone settles, choices surface one after another, a captured answer
drops a stone with one ring. The only loop is the slow "listening" breathe. "Freeze motion" and
reduced motion stop all of it.

Adult pages: drifting water, a light walking the stones, pointer parallax, tap to ripple,
scroll-linked entrances. Every pond has "Pause motion"; reduced motion starts paused; rendering
stops when off screen. Without WebGL the still picture and the text list remain.

## Accessibility

- AA contrast, visible marigold focus ring, keyboard reach for every control.
- 3D canvases are hidden from screen readers; nothing is only in 3D.
- Voice is never required.

## Content

Plain words. Name the action on the control. Say what happened and what to do next. Never
praise or grade an answer. Claim only what was tested.

## Do's and Don'ts

Do: use tokens; keep one standout action; test both tiers at 1366x768 and 400px.

Don't: add motion to the child screen that no action caused; load anything from another host;
add WebGL to `/child`; use red for a child's answer; add streaks, scores or timers.

## Governance

A new component or token must be reusable, carry no business logic, and work in its tier.
Change `tokens.css` and this file together.

Third party: Three.js 0.170.0 (MIT), vendored in `web/static/vendor/`.
