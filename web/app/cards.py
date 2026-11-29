"""Card schema, answer-leak check, and the keyless text-to-card fallback."""
from __future__ import annotations

import json
import re
from pathlib import Path

from pydantic import BaseModel, Field

from .engine import contains_phrase, content_words

SAMPLES = Path(__file__).resolve().parent.parent / "samples"

ICONS = ["leaf", "moon", "cloud", "sun", "water", "food", "home", "book", "number", "animal",
         "person", "star"]


class TapChoice(BaseModel):
    label: str
    icon: str = "star"


class Rubric(BaseModel):
    text: str = ""
    required: list[list[str]] = Field(default_factory=list)


class Ladder(BaseModel):
    rung_1_highlights: list[str] = Field(default_factory=list)
    rung_2_similar_example: str = ""
    rung_3_narrow_choices: list[str] = Field(default_factory=list)


class Card(BaseModel):
    card_id: str
    subject: str = "Homework"
    question_literal: str
    ncert_keywords: list[str] = Field(default_factory=list)
    concept_rubric: Rubric = Field(default_factory=Rubric)
    tap_choices: list[TapChoice] = Field(default_factory=list)
    scaffolding_ladder: Ladder = Field(default_factory=Ladder)
    parent_approved: bool = False


def leak_warnings(card: dict) -> list[str]:
    """Flag answer words that appear in hints the child sees before choosing."""
    question = card.get("question_literal", "")
    answers = [term for group in card.get("concept_rubric", {}).get("required", [])
               for term in group if not contains_phrase(question, term)]
    ladder = card.get("scaffolding_ladder", {})
    example = ladder.get("rung_2_similar_example", "")
    warnings = []
    leaked = sorted({a for a in answers if contains_phrase(example, a)})
    if leaked:
        warnings.append("The example hint gives away: " + ", ".join(leaked))
    highlighted = [h for h in ladder.get("rung_1_highlights", [])
                   if not contains_phrase(question, h)]
    if highlighted:
        warnings.append("Highlights must be words from the question: " + ", ".join(highlighted))
    if ladder.get("rung_3_narrow_choices"):
        warnings.append("The last hint narrows to 2 choices, one of them correct. Check it.")
    return warnings


def clean_cards(raw: list[dict]) -> list[dict]:
    """Validate model or user cards, drop broken ones and unsafe hint text."""
    out = []
    for number, item in enumerate(raw or [], start=1):
        if not isinstance(item, dict) or not str(item.get("question_literal", "")).strip():
            continue
        item = {**item, "card_id": f"q{number}"}
        try:
            card = Card.model_validate(item).model_dump()
        except ValueError:
            card = blank_card(number, str(item["question_literal"]))
        card["parent_approved"] = False
        card["tap_choices"] = card["tap_choices"][:3]
        ladder = card["scaffolding_ladder"]
        ladder["rung_3_narrow_choices"] = ladder["rung_3_narrow_choices"][:2]
        if any(w.startswith("The example hint") for w in leak_warnings(card)):
            ladder["rung_2_similar_example"] = ""
        ladder["rung_1_highlights"] = [h for h in ladder["rung_1_highlights"]
                                       if contains_phrase(card["question_literal"], h)]
        out.append(card)
    return out


def split_questions(text: str) -> list[str]:
    """Split pasted or dictated homework into separate questions."""
    marked = re.sub(r"(?i)\b(?:question|prashn|q)\s*(?:number\s*)?(?:\d+|one|two|three|four|five)"
                    r"\s*[\.\):,\-]?", "\n", text or "")
    marked = re.sub(r"(?:(?<=\s)|^)\d{1,2}[\.\)]\s+", "\n", marked)
    marked = re.sub(r"(?<=[\?।])\s+", "\n", marked)
    parts = [p.strip(" ;,.-\t") for p in re.split(r"[\n;]+", marked)]
    return [p for p in parts if len(p.split()) >= 3][:8]


def blank_card(number: int, question: str) -> dict:
    """A safe card that needs no model. The parent can add choices and answers."""
    words = list(dict.fromkeys(content_words(question)))[:4]
    return Card(
        card_id=f"q{number}",
        question_literal=question.strip(),
        ncert_keywords=words,
        scaffolding_ladder=Ladder(
            rung_1_highlights=words,
            rung_2_similar_example="Let's read it again slowly. Look at the coloured words.",
        ),
    ).model_dump()


def compile_offline(text: str) -> list[dict]:
    return [blank_card(i, q) for i, q in enumerate(split_questions(text), start=1)]


def load_samples() -> list[dict]:
    decks = []
    for path in sorted(SAMPLES.glob("*.json")):
        decks.append(json.loads(path.read_text(encoding="utf-8")))
    return decks
