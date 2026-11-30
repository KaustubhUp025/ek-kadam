"""Five-state turn controller.

Order matters: help request -> parent phrase -> wants to stop -> echo -> rubric match
-> (optional) model -> rules.
The engine only returns a state label. Every word a child sees comes from the
parent-approved card, never from a model.
"""
from __future__ import annotations

import re
import unicodedata

THINKING = "THINKING"
ECHOLALIA = "ECHOLALIA"
OFF_TOPIC_DRIFT = "OFF_TOPIC_DRIFT"
HELP_REQUEST = "HELP_REQUEST"
ANSWER_REACHED = "ANSWER_REACHED"

ECHO_THRESHOLD = 0.65
DRIFT_MIN_WORDS = 5

FILLERS = {"um", "umm", "uh", "uhh", "hmm", "hm", "er", "ah", "aa", "matlab", "woh", "wo", "toh",
           "अम्म", "हम्म", "मतलब", "वो"}

STOPWORDS = FILLERS | {
    "a", "an", "the", "is", "are", "am", "was", "were", "be", "to", "of", "in", "on", "at", "for",
    "and", "or", "it", "its", "they", "them", "this", "that", "do", "does", "i", "me", "my", "we",
    "you", "he", "she", "so", "because", "with", "has", "have", "there",
    "hai", "hain", "ka", "ki", "ke", "ko", "se", "me", "mein", "aur", "bhi", "hi", "na", "the",
    "tha", "thi", "kar", "karta", "karte", "karti", "liye", "kyunki", "ek",
    "है", "हैं", "का", "की", "के", "को", "से", "में", "और", "भी", "ही", "लिए", "था", "थी",
}

HELP_PATTERNS = [
    r"\b(answer|jawab|uttar)\b.{0,20}\b(bata|batao|btao|de|do|dedo)\b",
    r"\b(bata|batao|btao)\s*(do|na|dijiye)\b",
    r"\b(tell|give)\s+(me\s+)?(the\s+)?answer\b",
    r"^\s*tell me\b",
    r"\b(just|you|please|pls|plz|bas)\s+tell\s+me\b",
    r"\bexplain\s+(it|this)\b",
    r"\bi\s*('?m|\s+am)\s+stuck\b",
    r"\bwhat\s+is\s+it\s*\??\s*$",
    r"\bwhat\s+is\s+the\s+answer\b",
    r"\banswer\s+kya\b",
    r"\b(say|speak|read\s+out)\s+(me\s+)?(the\s+)?answer\b",
    r"\b(answer\s+(please|plz|pls)|(please|plz|pls)\s+answer)\b",
    r"\bwhat'?s\s+the\s+answer\b",
    r"\b(say|do)\s+it\s+for\s+me\b",
    r"\bwhat\s+(should|do)\s+i\s+(write|say)\b",
    r"\b(show|want|need)\s+(me\s+)?(the\s+)?answer\b",
    r"\bwrite\s+(it|this|the\s+answer)\s+for\s+me\b",
    r"\b(tum|aap)\s+(hi\s+)?(likh\s*do|likho|likhiye)\b",
    r"\bmujhe\s+(ye\s+|yeh\s+)?(nahi|nahin)\s+aata\b",
    r"\bi\s+(don'?t|do\s+not)\s+understand\b",
    r"(मुझे\s+(ये\s+|यह\s+)?नहीं\s+आता|समझ\s+(में\s+)?नहीं)",
    r"\bkya\s+(likhu|likhun|likhoon|likhna|bolu|bolun)\b",
    r"क्या\s*(लिखूँ|लिखूं|लिखू|बोलूँ|बोलूं)",
    r"\b(aap|tum)\s+(hi\s+)?(batao|bataiye|bolo|boliye)\b",
    r"\b(solve|kar)\s+(it\s+)?(kar\s*do|do)\b",
    r"\bsolve\s+(it|this|kar)\b",
    r"\b(help\s+me|help\s+karo|madad)\b",
    r"^\s*(please\s+|pls\s+|plz\s+)?help(\s+please|\s+pls|\s+plz)?\s*$",
    r"\b(need|want)\s+(some\s+|a\s+little\s+)?help\b",
    r"\b(give|show)\s+(me\s+)?(a\s+|some\s+|one\s+)?(clue|hint)\b",
    r"^\s*(a\s+|one\s+)?(clue|hint)(\s+(please|pls|plz|do|dedo|de|dijiye|chahiye))?\s*$",
    r"\b(hint|clue)\s+(do|dedo|de\s*do|dijiye|chahiye)\b",
    r"\b(answer|jawab|uttar|hint|madad)\s+chahiye\b",
    r"\bidk\b",
    r"\bcan\s+you\s+(just\s+)?(do|solve|write|answer|finish)\b",
    r"\b(kuch\s+)?samajh\s+(mein\s+|me\s+)?(nahi|nahin)\s+(aaya|aa\s+raha|aata)\b",
    r"\bno\s+idea\b",
    r"\b(i\s+don'?t\s+know|nahi\s+pata|nahin\s+pata|pata\s+nahi)\b",
    r"(बता\s*(दो|ओ|दीजिए)|जवाब\s+बता|मदद|पता\s+नहीं|नहीं\s+पता)",
]

# Only when the whole utterance is one of these: "nahi, tap band karna" is an answer.
STOPPING = {"stop", "stop it", "no more", "i don't want to", "i don't want to do this",
            "i dont want to", "i dont want to do this", "i am tired", "i'm tired", "im tired",
            "thak gaya", "thak gayi", "main thak gaya", "main thak gayi", "mujhe neend aa rahi hai",
            "i do not want to do this", "i do not want to do this homework",
            "i don't want to do this homework", "i dont want to do this homework",
            "leave me alone", "band karo", "बंद करो",
            "बस", "मैं थक गया", "मैं थक गई"}
REFUSING = {"no", "nahi", "nahin", "nahi nahi", "mujhe nahi karna", "nahi karna",
            "mujhe homework nahi karna", "nahi karunga", "nahi karungi", "main nahi karunga",
            "main nahi karungi", "नहीं करूंगा", "नहीं करूंगी", "नहीं",
            "नहीं करना", "मुझे नहीं करना",
            # Giving up or asking to move on: offer pictures or a break, never keep it.
            "i can't do this", "i cant do this", "i can not do this", "i cannot do this",
            "i give up", "skip", "skip it", "skip this", "next", "next question",
            "mujhse nahi hoga", "main nahi kar sakta", "main nahi kar sakti",
            "pass", "whatever", "forget it", "leave it", "i am bored", "i'm bored", "im bored",
            "this is boring", "boring", "chhodo", "chodo", "rehne do", "jaane do", "जाने दो",
            "छोड़ो", "रहने दो"}
# Asking to hear the question again: read it again, never keep it, never count a hint.
REPEATING = {"repeat", "repeat it", "repeat please", "please repeat", "can you repeat",
             "can you repeat that", "can you repeat it", "say it again", "say that again",
             "again", "once more", "read it again", "read again", "what was the question",
             "dobara", "dobara bolo", "phir se", "phir se bolo", "ek baar aur", "फिर से",
             "दोबारा", "दोबारा बोलो", "फिर से बोलो"}

NUMBER_WORDS = {
    "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven",
    "twelve", "twenty", "thirty", "forty", "fifty", "hundred", "ek", "do", "teen", "char",
    "paanch", "chhe", "saat", "aath", "nau", "das", "bees", "chaubis", "chaubees",
}


def normalize(text: str) -> str:
    """Lowercase and strip punctuation, keeping Devanagari vowel signs."""
    kept = []
    for ch in unicodedata.normalize("NFC", text or "").replace("’", "'").lower():
        category = unicodedata.category(ch)
        kept.append(ch if category[0] in "LMN" or ch in " '" else " ")
    return " ".join("".join(kept).split())


def tokens(text: str) -> list[str]:
    return normalize(text).split()


def content_words(text: str) -> list[str]:
    return [t for t in tokens(text) if t not in STOPWORDS]


def stem(word: str) -> str:
    return word[:-1] if len(word) > 3 and word.endswith("s") else word


def contains_phrase(text: str, phrase: str) -> bool:
    """Whole-word phrase match on normalized text, tolerant of plurals."""
    hay = " " + " ".join(stem(t) for t in tokens(text)) + " "
    needle = " ".join(stem(t) for t in tokens(phrase))
    return bool(needle) and f" {needle} " in hay


def is_help_request(text: str) -> bool:
    plain = normalize(text)
    return any(re.search(p, plain) for p in HELP_PATTERNS)


def wants_repeat(text: str) -> bool:
    return " ".join(t for t in tokens(text) if t not in FILLERS) in REPEATING


# Talk about the task rather than an answer. Kept only when every word is one of these, so
# "water" or "metal carries heat" is still an answer.
META_GLUE = {"i", "me", "my", "it", "this", "that", "the", "a", "is", "do", "you", "can", "please",
             "pls", "plz", "one", "more", "another", "some", "not", "no", "dont", "don't", "kya",
             "hai", "mujhe", "ye", "yeh", "to", "kaise", "karu", "karun", "karoon", "so", "sorry",
             "say", "again", "question", "mera", "mujhko", "kar", "do", "de", "dedo", "na",
             "मुझे", "दो", "ये", "यह", "क्या", "है", "मेरा"}
META_HELP = {"explain", "samjhao", "samjhaiye", "samjha", "hint", "hints", "clue", "answer", "ans",
             "answr", "jawab", "jawaab", "uttar", "help", "how", "dunno", "idea", "sure", "get",
             "batao", "bataiye", "chahiye", "kaise", "हिंट", "जवाब", "उत्तर", "चाहिए", "बताओ", "समझाओ", "कैसे"}
META_REPEAT = {"what", "huh", "pardon", "repeat", "again", "sorry", "kya", "फिर", "दोबारा"}
META_ACK = {"ok", "okay", "yes", "yeah", "haan", "ha", "han", "done", "right", "correct", "check",
            "sahi", "theek", "thik", "hmm", "हाँ", "हां", "ठीक", "सही"}


def talk_about_task(text: str) -> str | None:
    """"help", "repeat" or "ack" when the words are only about the task, else None."""
    said = [t for t in tokens(text) if t not in FILLERS]
    if not said:
        return None
    words = set(said)
    if words <= META_GLUE | META_REPEAT and words & (META_REPEAT - {"sorry"}):
        return "repeat"
    if words <= META_GLUE | META_REPEAT | META_ACK | {"answer", "ans"} and words & META_ACK:
        return "ack"      # "ok", "is it right?", "check my answer"
    if words <= META_GLUE | META_REPEAT | META_HELP | META_ACK and words & META_HELP:
        return "help"
    return None


def refusal(text: str) -> str | None:
    """"break" for stop or tired, "choices" for a bare no, else None."""
    said = " ".join(t for t in tokens(text) if t not in FILLERS)
    return "break" if said in STOPPING else "choices" if said in REFUSING else None


def rubric_hits(card: dict, text: str) -> list[str]:
    hits = []
    for group in card.get("concept_rubric", {}).get("required", []):
        found = next((term for term in group if contains_phrase(text, term)), None)
        if found:
            hits.append(found)
    return hits


def adds_new_idea(card: dict, text: str) -> bool:
    """True if a rubric term was spoken that the question itself did not contain."""
    question = card.get("question_literal", "")
    return any(not contains_phrase(question, hit) for hit in rubric_hits(card, text))


def echo_overlap(card: dict, text: str) -> float:
    said = [stem(t) for t in tokens(text) if t not in FILLERS]
    if len(said) < 3:
        return 0.0
    asked = {stem(t) for t in tokens(card.get("question_literal", ""))}
    return sum(1 for t in said if t in asked) / len(said)


def is_stumbling_start(card: dict, text: str) -> bool:
    """Fillers or a doubled word, without the question's opening word ("why", "name"): a child
    is probably building an answer out of the question's words. Wait; do not interrupt."""
    said = tokens(text)
    halting = any(t in FILLERS for t in said) or any(a == b for a, b in zip(said, said[1:]))
    opening = tokens(card.get("question_literal", ""))[:1]
    return halting and not set(opening) & set(said)


def is_fragment(card: dict, text: str) -> bool:
    """Fillers plus nothing but the question's own words ("umm, the plants..."): not finished."""
    asked = {stem(w) for w in content_words(card.get("question_literal", ""))}
    said = content_words(text)
    return any(t in FILLERS for t in tokens(text)) and bool(said) and all(stem(w) in asked for w in said)


def matched_phrase(text: str, echo_phrases: list[dict]) -> dict | None:
    for item in echo_phrases or []:
        if contains_phrase(text, item.get("phrase", "")):
            return item
    return None


def card_vocabulary(card: dict) -> set[str]:
    parts = [card.get("question_literal", "")]
    parts += card.get("ncert_keywords", [])
    parts += [c.get("label", "") for c in card.get("tap_choices", [])]
    for group in card.get("concept_rubric", {}).get("required", []):
        parts += group
    return {stem(w) for part in parts for w in content_words(part)}


def looks_like_drift(card: dict, text: str) -> bool:
    said = content_words(text)
    if len(said) < DRIFT_MIN_WORDS:
        return False
    if card.get("subject", "").lower().startswith("math"):
        if any(t.isdigit() or t in NUMBER_WORDS - {"do", "ek"} for t in said):
            return False
    vocabulary = card_vocabulary(card)
    return not any(stem(w) in vocabulary for w in said)


def classify(card: dict, text: str, echo_phrases: list[dict] | None = None,
             final: bool = False, judge=None) -> dict:
    """Return {"state", "source", "hits", "action"} for what has been said so far.

    `judge` is an optional callable(card, text) -> state label or None.
    """
    def result(state: str, source: str, action: str | None = None) -> dict:
        return {"state": state, "source": source, "hits": rubric_hits(card, text), "action": action}

    if wants_repeat(text):
        return result(THINKING, "repeat", "repeat")
    if not content_words(text) and not is_help_request(text):
        return result(THINKING, "rules")
    if is_help_request(text):
        # "Plants need sunlight... just tell me if it's right" is an attempt: keep their words.
        if final and rubric_hits(card, text) and adds_new_idea(card, text):
            return result(ANSWER_REACHED, "rubric")
        return result(HELP_REQUEST, "rules")
    phrase = matched_phrase(text, echo_phrases or [])
    if phrase:
        return result(ECHOLALIA, "parent_phrase", phrase.get("action", "choices"))
    wants_out = refusal(text)
    if wants_out and not rubric_hits(card, text):
        # Never keep it as the answer. While they may still be talking, wait.
        if not final:
            return result(THINKING, "rules")
        return result(ECHOLALIA, "refusal", wants_out)
    if final and not rubric_hits(card, text):
        meta = talk_about_task(text)
        if meta == "help":
            return result(HELP_REQUEST, "rules")
        if meta == "repeat":
            return result(THINKING, "repeat", "repeat")
        if meta == "ack":
            return result(THINKING, "ack")
    if echo_overlap(card, text) >= ECHO_THRESHOLD and not adds_new_idea(card, text):
        if is_stumbling_start(card, text):
            return result(THINKING, "stumble")
        return result(ECHOLALIA, "question_repeat", "choices")
    if is_fragment(card, text):
        return result(THINKING, "stumble")
    if rubric_hits(card, text) and adds_new_idea(card, text):
        return result(ANSWER_REACHED, "rubric")
    if judge:
        verdict = judge(card, text)
        if verdict in {THINKING, OFF_TOPIC_DRIFT, ANSWER_REACHED}:
            return result(verdict, "model")
    if looks_like_drift(card, text):
        return result(OFF_TOPIC_DRIFT, "rules")
    return result(ANSWER_REACHED if final else THINKING, "rules")
