"""Speak the app's fixed words once with Gemini TTS and commit the clips.

    python tools/make_audio.py --project YOUR_GCP_PROJECT      (needs gcloud login and ffmpeg)

Only text that ships with the app is sent: fixed messages, the sample cards and the judge
tour. Nothing a child or parent says or types ever reaches this script, and the running app
never calls a voice service. Without a clip the browser's own voice is used.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import io
import json
import shutil
import subprocess
import tempfile
import urllib.request
import wave
from pathlib import Path

WEB = Path(__file__).resolve().parent.parent / "web"
OUT = WEB / "static" / "audio"
MODEL = "gemini-3.8-flash-tts"
VOICES = {"app": "Sulafat", "narrator": "Charon", "child": "Leda"}   # child = simulated

# How each voice speaks: (who is speaking, how). The model reads these as direction, not script.
# The app and narrator are calm and unhurried. The simulated child speaks the way the app is
# built for: flat even pitch, long pauses, repeated or restarted words where the line has them.
STYLE = {
    "app": ("The app's voice: a patient teacher sitting beside a young autistic child.",
            "Slow, soft and calm. Warm and low. A gentle pause between sentences. "
            "Never excited, never rushed."),
    "narrator": ("A calm narrator showing a homework app to visitors.",
                 "Calm, warm and unhurried. A short pause between sentences."),
    "child": ("A seven-year-old autistic Indian child doing homework, speaking Hinglish.",
              "Small, young, high voice. Flat, even pitch with little rise and fall. Slow, with "
              "long silent pauses at each ellipsis. Where a word is repeated or cut short, say it "
              "exactly as written, once. Matter-of-fact: not sad, not acted, not exaggerated."),
}
CHILD_PITCH = 1.15   # raise the simulated child's voice a little; tempo is kept
TRIES = 4

# Fixed messages, word for word as the screens show them (a test checks this).
FIXED = [
    "I can't tell the answer. Look at the coloured words.",
    "Read the question once more, slowly.",
    "You can talk, or tap a picture.",
    "That's okay. Tap a picture, or take a break.",
    "You can talk. Take your time.",
    "That's okay. You can take a break.",
    "Take your time.",
    "Break time. There is no hurry.",
    "Answer captured.",
]


def drift_line(question: str) -> str:
    return f"Let's come back to: {question}"


def lines() -> list[tuple[str, str]]:
    """Every (speaker, text) pair the app can play."""
    wanted = [("app", text) for text in FIXED]
    for path in sorted((WEB / "samples").glob("*.json")):
        for card in json.loads(path.read_text(encoding="utf-8"))["cards"]:
            question = card["question_literal"]
            wanted += [("app", question), ("app", drift_line(question))]
            example = card["scaffolding_ladder"]["rung_2_similar_example"]
            if example:
                wanted.append(("app", example))
    tour = json.loads((WEB / "static" / "tour.json").read_text(encoding="utf-8"))
    wanted += [("narrator", tour["intro"]), ("narrator", tour["outro"])]
    wanted += [("child", text) for text in tour["extra_child_lines"]]
    for moment in tour["moments"]:
        wanted += [("narrator", moment["before"]), ("narrator", moment["after"]),
                   ("child", moment["heard"])]
    return list(dict.fromkeys(wanted))


def prompt(speaker: str, text: str) -> str:
    """Labelled sections: with plain "Say ...:" the model read the direction aloud."""
    profile, notes = STYLE[speaker]
    return (f"# AUDIO PROFILE\n{profile}\n\n### DIRECTOR'S NOTES\n{notes}\n"
            f"Speak only the transcript. Never read these notes aloud.\n\n#### TRANSCRIPT\n{text}")


def clip_name(speaker: str, text: str) -> str:
    key = f"{MODEL}|{VOICES[speaker]}|{prompt(speaker, text)}|{CHILD_PITCH if speaker == 'child' else 1}"
    return hashlib.sha256(key.encode()).hexdigest()[:16] + ".mp3"


def longest(speaker: str, text: str) -> float:
    """A clip much longer than this read the notes aloud or added words: make it again."""
    return 4 + len(text) * (0.22 if speaker == "child" else 0.16)


def seconds(wav: bytes) -> float:
    with wave.open(io.BytesIO(wav)) as audio:
        return audio.getnframes() / audio.getframerate()


def synthesize(project: str, token: str, speaker: str, text: str) -> bytes:
    """The first take that fits; the shortest of the tries if none does."""
    takes = []
    for _ in range(TRIES):
        wav = _synthesize(project, token, speaker, text)
        if seconds(wav) <= longest(speaker, text):
            return wav
        takes.append(wav)
    print(f"  no take within {longest(speaker, text):.0f}s, kept the shortest: {text}")
    return min(takes, key=seconds)


def _synthesize(project: str, token: str, speaker: str, text: str) -> bytes:
    url = (f"https://aiplatform.googleapis.com/v1/projects/{project}/locations/global/"
           f"publishers/google/models/{MODEL}:generateContent")
    body = {"contents": [{"role": "user", "parts": [{"text": prompt(speaker, text)}]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {
                "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": VOICES[speaker]}}}}}
    request = urllib.request.Request(url, json.dumps(body).encode(), {
        "Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=120) as response:
        part = json.load(response)["candidates"][0]["content"]["parts"][0]
    return base64.b64decode(part["inlineData"]["data"])


def to_mp3(wav: bytes, target: Path, pitch: float = 1.0) -> None:
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder) / "clip.wav"
        source.write_bytes(wav)
        with wave.open(io.BytesIO(wav)) as audio:
            rate = audio.getframerate()
        shift = (["-af", f"asetrate={rate * pitch:.0f},aresample={rate},atempo={1 / pitch:.4f}"]
                 if pitch != 1.0 else [])
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(source), *shift,
                        "-ac", "1", "-b:a", "48k", str(target)], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", required=True)
    args = parser.parse_args()
    gcloud = shutil.which("gcloud") or "gcloud"
    token = subprocess.run([gcloud, "auth", "print-access-token"], capture_output=True,
                           text=True, check=True).stdout.strip()
    OUT.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, dict[str, str]] = {speaker: {} for speaker in VOICES}
    for speaker, text in lines():
        name = clip_name(speaker, text)
        if not (OUT / name).exists():
            to_mp3(synthesize(args.project, token, speaker, text), OUT / name,
                   CHILD_PITCH if speaker == "child" else 1.0)
            print(f"{speaker:9} {text}")
        manifest[speaker][text] = name
    used = {name for clips in manifest.values() for name in clips.values()}
    for stale in OUT.glob("*.mp3"):
        if stale.name not in used:
            stale.unlink()
    (OUT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(used)} clips")


if __name__ == "__main__":
    main()
