# lesson_engine.py
import uuid
import json
from pathlib import Path
from datetime import datetime
from difflib import SequenceMatcher
from typing import Dict
from api.eleven_client import tts_synthesize_bytes

LESSONS_FILE = Path("lessons.json")

if not LESSONS_FILE.exists():
    # minimal fallback lessons (you can replace with the richer JSON later)
    LESSONS = {
        "vocabulary": [
            {"id":"vocab_apple","type":"vocab","prompt":"Apple","example":"This is an apple."},
            {"id":"vocab_book","type":"vocab","prompt":"Book","example":"I read a book."}
        ],
        "phonetics":[
            {"id":"phon_a","type":"phonetics","prompt":"The sound of A as in apple","example":"Apple"},
            {"id":"phon_min_pair","type":"phonetics","prompt":"Ship and sheep","example":"ship - sheep"}
        ],
        "patterns":[
            {"id":"pattern_iam","type":"pattern","prompt":"I am happy.","template":"I am ___","example":"I am happy."},
            {"id":"pattern_ihave","type":"pattern","prompt":"I have two brothers.","template":"I have ___","example":"I have two brothers."}
        ],
        "roleplay":[
            {"id":"role_grocery","type":"roleplay","prompt":"Clerk: Would you like a bag?","example":"Yes, please."}
        ],
        "story":[
            {"id":"story_001","type":"story","prompt":"Short story: The little bird","example":"The little bird flew away."}
        ],
        "fluency":[
            {"id":"fluency_001","type":"fluency","prompt":"Technology is changing our world quickly.","example":"Technology is changing our world quickly."}
        ]
    }
else:
    LESSONS = json.loads(LESSONS_FILE.read_text(encoding="utf-8"))

SESSIONS: Dict[str, dict] = {}

def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower().strip(), b.lower().strip()).ratio()

def start_session(user: str, module: str = "vocabulary") -> dict:
    sid = uuid.uuid4().hex
    items = LESSONS.get(module, [])
    session = {
        "id": sid,
        "user": user,
        "module": module,
        "items": items,
        "index": 0,
        "created_at": datetime.utcnow().isoformat(),
        "history": []
    }
    SESSIONS[sid] = session
    return session

async def next_prompt(session_id: str):
    session = SESSIONS.get(session_id)
    if not session:
        raise KeyError("session not found")
    idx = session["index"]
    if idx >= len(session["items"]):
        return {"done": True}
    item = session["items"][idx]
    text = item.get("prompt") or item.get("example") or ""
    # synthesize via ElevenLabs — returns bytes (mp3)
    audio_bytes = await tts_synthesize_bytes(text)
    # save audio to static folder
    out_dir = Path("static/tts") / session_id
    out_dir.mkdir(parents=True, exist_ok=True)
    fname = f"{uuid.uuid4().hex}.mp3"
    out_path = out_dir / fname
    out_path.write_bytes(audio_bytes)
    web_path = f"/static/tts/{session_id}/{fname}"
    return {"done": False, "item": item, "prompt_text": text, "tts_url": web_path}

def submit_and_score(session_id: str, transcript: str):
    session = SESSIONS.get(session_id)
    if not session:
        raise KeyError("session not found")
    idx = session["index"]
    if idx >= len(session["items"]):
        expected = ""
    else:
        expected = session["items"][idx].get("prompt") or session["items"][idx].get("example","")
    # scoring: word accuracy + sequence similarity
    expected_words = [w for w in expected.lower().split() if w.strip()]
    got_words = [w for w in transcript.lower().split() if w.strip()]
    matches = sum(1 for e,g in zip(expected_words, got_words) if e==g)
    word_acc = (matches / max(1,len(expected_words)))
    seq_sim = _similarity(expected, transcript)
    composite = 0.7 * word_acc + 0.3 * seq_sim
    score = round(composite * 100,1)
    # simple feedback
    if score >= 90:
        feedback = "Excellent!"
    elif score >= 70:
        feedback = "Good — small improvements"
    elif score >= 50:
        feedback = "Keep practicing"
    else:
        feedback = "Try again — listen carefully and repeat slowly"
    # log
    rec = {"item_id": session["items"][idx].get("id",""), "expected": expected, "transcript": transcript, "score": score, "feedback": feedback}
    session["history"].append(rec)
    # advance
    session["index"] += 1
    return {"transcript": transcript, "score": score, "feedback": feedback}
