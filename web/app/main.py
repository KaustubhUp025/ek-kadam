"""Ek Kadam web service. Starts with no keys and no models."""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, TypeAdapter

from . import brain_client, cards, engine, explain, guard, ingest, merger

STATIC = Path(__file__).resolve().parent.parent / "static"
app = FastAPI(title="Ek Kadam", docs_url=None, redoc_url=None)


@app.middleware("http")
async def revalidate_pages_and_code(request: Request, call_next):
    """Pages, scripts and styles change between deploys: browsers must check before reusing them.
    Voice clips and fonts never change under the same name, so they may be cached."""
    response = await call_next(request)
    path = request.url.path
    if not path.startswith(("/static/audio/", "/static/assets/")) and not path.startswith("/api/"):
        response.headers.setdefault("Cache-Control", "no-cache")
    return response


def _client(request: Request) -> str:
    # Anyone can send this header. Trust it only behind a proxy that appends to it (Cloud Run).
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded and os.getenv("TRUST_PROXY") == "1":
        return forwarded.split(",")[-1].strip()
    return request.client.host if request.client else "?"


@app.get("/")
def parent_page():
    return FileResponse(STATIC / "parent.html")


@app.get("/child")
def child_page():
    return FileResponse(STATIC / "child.html")


@app.get("/sheet")
def sheet_page():
    return FileResponse(STATIC / "sheet.html")


@app.get("/api/status")
def status(request: Request, x_access_code: str | None = Header(None)):
    client = _client(request)
    guard.rate_limit(client)
    if not guard.ai_enabled() or not guard.budget_left():
        return {"ai": "not_configured", "needs_code": False}
    if not guard.code_ok(x_access_code, client):   # never wakes the GPU without the code
        return {"ai": "locked", "needs_code": True}
    ready = brain_client.health()
    return {"ai": "ready" if ready else "waking", "needs_code": bool(guard.access_code())}


@app.get("/api/samples")
def samples():
    return cards.load_samples()


class CompileText(BaseModel):
    text: str = Field(max_length=20_000)


class CheckCard(BaseModel):
    card: cards.Card


class EchoPhrase(BaseModel):
    phrase: str = Field(max_length=80)
    action: str = Field("choices", max_length=10)


PHRASES = TypeAdapter(list[EchoPhrase])


@app.post("/api/check")
def check_card(body: CheckCard, request: Request):
    guard.rate_limit(_client(request))
    return {"warnings": cards.leak_warnings(body.card.model_dump())}


@app.post("/api/compile/text")
def compile_text(body: CompileText, request: Request, x_access_code: str | None = Header(None)):
    guard.rate_limit(_client(request))
    text = body.text.strip()[: guard.MAX_TEXT]
    if not text:
        raise HTTPException(400, "Add some homework text first.")
    if guard.ai_allowed(x_access_code, _client(request)) and guard.spend():
        reply = brain_client.compile_cards(text=text) or {}
        made = cards.clean_cards(reply.get("cards", []))
        if made:
            return {"cards": made, "engine": "model"}
    return {"cards": cards.compile_offline(text), "engine": "rules"}


@app.post("/api/compile/file")
async def compile_file(request: Request, file: UploadFile = File(...),
                       x_access_code: str | None = Header(None)):
    guard.rate_limit(_client(request))
    if not guard.ai_allowed(x_access_code, _client(request)):
        raise HTTPException(503, "Photo reading needs the AI service, which is not set up "
                                 "here. Paste the questions as text instead.")
    data = await guard.read_limited(file, guard.MAX_UPLOAD)
    images = await run_in_threadpool(ingest.to_images, data)
    if not guard.spend():   # counted only once the file is known to be readable
        raise HTTPException(503, "The AI has done all the work it may do today. "
                                 "Paste the questions as text instead.")
    reply = await run_in_threadpool(brain_client.compile_cards, "", images) or {}
    transcript = reply.get("transcript", [])[:30]
    proposed = cards.clean_cards(reply.get("cards", []))
    made, copied = cards.cards_from_page(proposed, transcript)
    if not made:
        raise HTTPException(502, "The AI could not read questions from this file. "
                                 "It may still be waking up; try again or paste the text.")
    return {"cards": made, "engine": "page" if copied else "model", "transcript": transcript,
            "dropped": 0 if copied else len(proposed) - len(made)}


@app.post("/api/turn")
async def turn(request: Request,
               card: str = Form(...),
               cleaned: str = Form(""),
               browser_text: str = Form(""),
               echo_phrases: str = Form("[]"),
               final: bool = Form(False),
               audio: UploadFile | None = File(None),
               x_access_code: str | None = Header(None)):
    """Classify what the child has said so far in this turn."""
    guard.rate_limit(_client(request))
    if len(card) > guard.MAX_JSON or len(echo_phrases) > guard.MAX_JSON:
        raise HTTPException(413, "Card data is too large.")
    try:
        card_data = cards.Card.model_validate_json(card).model_dump()
        phrases = [p.model_dump() for p in PHRASES.validate_json(echo_phrases)[:20]]
    except ValueError as error:
        raise HTTPException(400, "Bad card data.") from error

    use_ai = guard.ai_allowed(x_access_code, _client(request))
    heard, heard_by = browser_text.strip()[: guard.MAX_TEXT], "browser" if browser_text else "none"
    if audio is not None and use_ai and guard.spend():
        data = await guard.read_limited(audio, guard.MAX_AUDIO)
        hints = card_data.get("ncert_keywords", []) + [p.get("phrase", "") for p in phrases]
        whisper = await run_in_threadpool(brain_client.transcribe, data, hints)
        if whisper is not None:
            heard, heard_by = whisper.strip(), "whisper"

    cleaned = cleaned.strip()[: guard.MAX_TEXT]
    heard = heard[: guard.MAX_TEXT]
    merged = await run_in_threadpool(merger.merge, card_data, heard, cleaned)

    def judge_counted(card: dict, text: str) -> str | None:
        # Counted here, so turns the rules settle on their own cost nothing.
        return brain_client.judge(card, text) if guard.spend() else None

    judge = judge_counted if use_ai else None

    # A help request or echo in either transcript counts: cleanup may remove repeats.
    verdict = await run_in_threadpool(
        engine.classify, card_data, merged["text"], phrases, final, judge)
    if cleaned and heard:
        raw_verdict = await run_in_threadpool(
            engine.classify, card_data, heard, phrases, final)
        if raw_verdict["state"] in {engine.HELP_REQUEST, engine.ECHOLALIA} \
                and verdict["state"] != engine.ANSWER_REACHED:
            verdict = raw_verdict
        elif raw_verdict["source"] == "stumble" and verdict["source"] == "question_repeat":
            verdict = raw_verdict

    return {**verdict, "heard": heard, "heard_by": heard_by, "cleaned": cleaned,
            "answer": merged["text"], "diff": merged["diff"],
            "fillers_heard": merged["fillers_heard"],
            "self_corrections": merged["self_corrections"]}


app.include_router(explain.router(_client))   # judge view
app.mount("/static", StaticFiles(directory=STATIC), name="static")
