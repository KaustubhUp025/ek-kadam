import json
import re
import sys
from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools"))
import make_audio  # noqa: E402

AUDIO = ROOT / "web" / "static" / "audio"
MANIFEST = json.loads((AUDIO / "manifest.json").read_text(encoding="utf-8"))


def test_every_spoken_line_has_a_committed_clip():
    missing = [(who, text) for who, text in make_audio.lines()
               if not (AUDIO / MANIFEST[who].get(text, "missing")).is_file()]
    assert not missing


def test_fixed_messages_match_the_screens():
    scripts = "".join((ROOT / "web" / "static" / "js" / name).read_text(encoding="utf-8")
                      for name in ("turn.js", "judge.js"))
    assert not [text for text in make_audio.FIXED if text not in scripts]


def test_clips_are_served_as_audio():
    name = next(iter(MANIFEST["app"].values()))
    reply = TestClient(app).get(f"/static/audio/{name}")
    assert reply.status_code == 200 and reply.headers["content-type"] == "audio/mpeg"


def test_every_example_button_has_a_child_voice():
    script = (ROOT / "web" / "static" / "js" / "judge.js").read_text(encoding="utf-8")
    block = script[script.index("const SCENARIOS"):script.index("// In the engine")]
    heard = re.findall(r'heard: "([^"]+)"', block)
    assert len(heard) == 7 and not [line for line in heard if line not in MANIFEST["child"]]
