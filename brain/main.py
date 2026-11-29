"""Private GPU service: Whisper for speech, Qwen 2.5 VL (via Ollama) for judging and cards.

Deployed without public access; only the web service's account may call it.
"""
from __future__ import annotations

import base64
import binascii
import json
import logging
import os
import threading
import time

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from audio import UnsupportedAudio
from audio import decode as decode_audio
from prompts import (COMPILE_SCHEMA, COMPILE_SYSTEM, JUDGE_SCHEMA, JUDGE_SYSTEM,
                     TRANSCRIBE_SCHEMA, TRANSCRIBE_SYSTEM)

log = logging.getLogger("brain")
logging.basicConfig(level=logging.INFO)

OLLAMA = os.getenv("OLLAMA_URL", "http://127.0.0.1:11434")
MODEL = os.getenv("VL_MODEL", "qwen2.5vl:7b")
WHISPER_DIR = os.getenv("WHISPER_DIR", "/models/whisper")
LANGUAGE = os.getenv("WHISPER_LANGUAGE") or None   # None lets Whisper detect it

app = FastAPI(title="Ek Kadam brain", docs_url=None, redoc_url=None)
state = {"whisper": None, "llm": False, "error": ""}
whisper_lock = threading.Lock()
decode_slot = threading.Semaphore(2)   # bounds peak memory


def chat(system: str, user: str, schema: dict, images: list[str] | None = None,
         timeout: float = 170) -> dict:
    message = {"role": "user", "content": user}
    if images:
        message["images"] = images
    response = httpx.post(f"{OLLAMA}/api/chat", timeout=timeout, json={
        "model": MODEL, "stream": False, "format": schema, "keep_alive": -1,
        "messages": [{"role": "system", "content": system}, message],
        "options": {"temperature": 0, "num_ctx": 8192},
    })
    response.raise_for_status()
    return json.loads(response.json()["message"]["content"])


def warm() -> None:
    """Load both models once, after the server is already listening."""
    try:
        from faster_whisper import WhisperModel

        started = time.time()
        state["whisper"] = WhisperModel(WHISPER_DIR, device="cuda", compute_type="int8_float16")
        log.info("whisper loaded in %.0fs", time.time() - started)
        for _ in range(60):
            try:
                chat(JUDGE_SYSTEM, "Question: warm up\nChild said: hello", JUDGE_SCHEMA)
                break
            except httpx.ConnectError:
                time.sleep(1)
        state["llm"] = True
        log.info("models ready in %.0fs", time.time() - started)
    except Exception as error:  # report through /health instead of crashing
        state["error"] = str(error)[:300]
        log.exception("model load failed")


@app.on_event("startup")
def start_loading() -> None:
    threading.Thread(target=warm, daemon=True).start()


@app.get("/health")
def health():
    return {"ready": bool(state["whisper"] and state["llm"]), "error": state["error"]}


def decode(data: str) -> bytes:
    try:
        return base64.b64decode(data, validate=True)
    except (binascii.Error, ValueError) as error:
        raise HTTPException(400, "bad base64") from error


class Speech(BaseModel):
    audio_b64: str = Field(max_length=3_000_000)
    hints: list[str] = Field(default_factory=list, max_length=30)


@app.post("/stt")
def stt(body: Speech):
    if state["whisper"] is None:
        raise HTTPException(503, "loading")
    data = decode(body.audio_b64)
    if not decode_slot.acquire(timeout=10):
        raise HTTPException(503, "busy")
    try:
        samples = decode_audio(data)
    except UnsupportedAudio as error:
        raise HTTPException(415, str(error)) from error
    finally:
        decode_slot.release()
    words = ", ".join(h[:60] for h in body.hints if h)
    if not whisper_lock.acquire(timeout=10):
        raise HTTPException(503, "busy")
    try:
        segments, info = state["whisper"].transcribe(
            samples, language=LANGUAGE, vad_filter=True,
            condition_on_previous_text=False, beam_size=3,
            initial_prompt=f"Umm, uh... school homework in Hinglish. {words}"[:400])
        text = " ".join(s.text.strip() for s in segments)
    finally:
        whisper_lock.release()
    return {"text": text, "language": info.language}


class Judge(BaseModel):
    question: str = Field(max_length=500)
    rubric: str = Field("", max_length=500)
    speech: str = Field(max_length=4000)


@app.post("/judge")
def judge(body: Judge):
    if not state["llm"]:
        raise HTTPException(503, "loading")
    user = (f"Question: {body.question}\nAn attempt means: {body.rubric}\n"
            f"Child said: {body.speech}")
    return chat(JUDGE_SYSTEM, user, JUDGE_SCHEMA, timeout=20)


class Homework(BaseModel):
    text: str = Field("", max_length=4000)
    images_b64: list[str] = Field(default_factory=list, max_length=3)


@app.post("/compile")
def compile_cards(body: Homework):
    if not state["llm"]:
        raise HTTPException(503, "loading")
    for image in body.images_b64:
        if len(image) > 4_000_000:
            raise HTTPException(413, "image too large")
        decode(image)
    # Two steps for photos: copy the words first, then make cards from that copy only.
    # Making cards straight from a hard photo produced questions that were not on the page.
    lines: list[str] = []
    for image in body.images_b64:
        seen = chat(TRANSCRIBE_SYSTEM, "Copy the homework on this page.", TRANSCRIBE_SCHEMA, [image])
        if seen.get("readable"):
            lines += [line.strip() for line in seen.get("lines", []) if line.strip()]
    lines = list(dict.fromkeys(lines))[:30]
    text = "\n".join(lines) if body.images_b64 else body.text
    if not text.strip():
        return {"cards": [], "transcript": []}
    made = chat(COMPILE_SYSTEM, f"Homework:\n{text[:4000]}", COMPILE_SCHEMA)
    return {"cards": made.get("cards", [])[:8], "transcript": lines}
