<!-- impeccable:product-schema 1 -->
# Ek Kadam

## Platform
web

## Stack
FastAPI serving static HTML, CSS and JavaScript. No build step, no CDN; everything runs offline
under `docker compose`.

## Users
- **The learner**: autistic, any age, doing Indian school or open-school (NIOS) homework; may be
  minimally verbal or echo. Uses one card at a time, often with an adult nearby.
- **The adult who sets it up**: a parent, carer, teacher or the learner themselves. Adds the
  homework, checks every card, chooses who speaks.
- **A first-time evaluator** (judge, teacher, therapist): wants to see "help, never answer"
  working within a minute, with no microphone or keys.

## Product Purpose
Help a learner start, stay with and finish **their own** answer by voice, tap or typing.
It never supplies the answer.

## Positioning
A homework helper, not a tutor and not a chatbot.

## Operating Context
Home, phone or laptop, often in a busy household. Evaluators: laptop at 1366x768 or a phone.

## Capabilities and Constraints
- The learner sees only approved card text, fixed messages and their own words.
- Wispr Flow is for users 16 or older (or with written permission); under-16 safe mode is default.
- It does not teach, assess or diagnose.

## Brand Commitments
Name "Ek Kadam" (one step); the steps shown as a labelled rail; the stepping-stone logo.

## Evidence on Hand
Automated tests and computer-generated voices only. No autistic person has tried it yet; a
review by an autistic person or a carer is planned. Design guidance and its sources are in
DESIGN.md.

## Product Principles
1. One step at a time: one question, one action that stands out.
2. Silence is fine: no countdowns, streaks, scores or buzzers.
3. The learner's words stay the learner's.
4. Show adults how a decision was made.

## Accessibility & Inclusion
- Plain by default: no scenery, textures or ambient animation on any page.
- Predictable positions and large targets; words beside every icon and state.
- Movement only after an action or while someone speaks; Freeze motion stops it and is remembered.
- Sound is named on any control that plays it; captions accompany the narrated tour.
- Voice is never required. Text meets WCAG AA contrast.
