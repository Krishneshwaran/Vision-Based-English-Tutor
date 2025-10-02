from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from bson.objectid import ObjectId
from pymongo import MongoClient
import os
import uuid
import tempfile
import subprocess
from pathlib import Path
from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from dotenv import load_dotenv
load_dotenv()
# ----------------------------
# ElevenLabs & Lesson Imports
# ----------------------------
from api.eleven_client import tts_synthesize, stt_transcribe_bytes
from api.lesson_engine import start_session, next_prompt, submit_and_score

# ----------------------------
# Facial Recognition Import
# ----------------------------
from face.face_detect import FaceRecognitionSystem

# ----------------------------
# MongoDB Atlas Connection
# ----------------------------
MONGO_URI = os.getenv("MONGO_URI", "mongodb+srv://krish:krish@study.po9dv.mongodb.net/")
client = MongoClient(MONGO_URI)
db = client["vayadi"]
users_collection = db["users"]

# ----------------------------
# FastAPI App
# ----------------------------
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------
# Models
# ----------------------------
class UserResponse(BaseModel):
    id: str
    name: str
    num_snapshots: Optional[int] = None
    created_at: Optional[str] = None
    last_seen: Optional[str] = None
    registration_method: Optional[str] = None

# ----------------------------
# Helper Functions
# ----------------------------
def serialize_user(doc):
    return UserResponse(
        id=str(doc["_id"]),
        name=doc["name"],
        num_snapshots=doc.get("metadata", {}).get("num_snapshots"),
        created_at=str(doc.get("created_at", "")),
        last_seen=str(doc.get("last_seen", "")),
        registration_method=doc.get("metadata", {}).get("registration_method")
    )

# Serve TTS static files
Path("static/tts").mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory="static"), name="static")

# ----------------------------
# Facial Recognition Route
# ----------------------------
@app.get("/api/facial_scan")
def facial_scan():
    """
    Run face detection and recognition
    """
    try:
        system = FaceRecognitionSystem(similarity_threshold=0.55)
        name = system.recognize_face_live()  # returns first recognized user
        system.close()
        return JSONResponse(content={"status": "success", "user": name})
    except Exception as e:
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=500)

# ----------------------------
# User Management Routes
# ----------------------------
@app.get("/api/users")
def list_users():
    users = users_collection.find({}, {"embedding": 0})
    return [serialize_user(user) for user in users]

@app.get("/api/users/{name}")
def get_user(name: str):
    user = users_collection.find_one({"name": name}, {"embedding": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return serialize_user(user)

@app.put("/api/users/{name}/last_seen")
def update_last_seen(name: str):
    result = users_collection.update_one(
        {"name": name},
        {"$set": {"last_seen": datetime.utcnow()}}
    )
    if result.matched_count == 0:
        raise HTTPException(status_code=404, detail="User not found")
    return {"status": "success", "message": "Last seen updated"}

# ----------------------------
# AI Tutor / Phase 4 Routes
# ----------------------------
class StartSessionRequest(BaseModel):
    user: str = "guest"
    module: str = "vocabulary"

@app.post("/api/session/start")
async def api_start(req: StartSessionRequest):
    session = start_session(req.user, req.module)
    return {"status": "ok", "session_id": session["id"], "module": req.module}

@app.get("/api/session/{session_id}/next")
async def api_next(session_id: str):
    try:
        return await next_prompt(session_id)
    except KeyError:
        raise HTTPException(404, "session not found")
    
@app.get("/api/tts")
def tts_endpoint(
    text: str = Query(..., description="Text to speak"),
    emotion: str = Query(None, description="Emotion tag, e.g., whisper, angry")
):
    """
    Convert text to speech using ElevenLabs.
    Returns MP3 file.
    """
    try:
        file_path = tts_synthesize(text=text, emotion=emotion, out_file="tts_output.mp3")
        return FileResponse(file_path, media_type="audio/mpeg")
    except Exception as e:
        return {"status": "error", "message": str(e)}

from typing import Tuple

async def _convert_to_wav_bytes(upload: UploadFile) -> Tuple[bytes, str]:
    """
    Converts uploaded audio (webm/ogg/mp3) to WAV for ElevenLabs STT
    """
    data = await upload.read()
    header = data[:4]
    if header == b'RIFF':  # already WAV
        return data, upload.filename
    with tempfile.NamedTemporaryFile(suffix=Path(upload.filename).suffix, delete=False) as tf:
        tf.write(data)
        in_path = tf.name
    out_path = in_path + ".wav"
    cmd = ["ffmpeg", "-y", "-i", in_path, "-ar", "16000", "-ac", "1", out_path]
    proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if proc.returncode != 0:
        try: os.remove(in_path)
        except: pass
        raise HTTPException(status_code=500, detail=f"ffmpeg conversion failed: {proc.stderr.decode()}")
    with open(out_path, "rb") as f:
        wav_bytes = f.read()
    try:
        os.remove(in_path)
        os.remove(out_path)
    except: pass
    return wav_bytes, "audio.wav"

@app.post("/api/session/{session_id}/submit")
async def api_submit(session_id: str, file: UploadFile = File(...)):
    # convert audio to WAV
    try:
        wav_bytes, filename = await _convert_to_wav_bytes(file)
    except HTTPException as e:
        raise e
    # send to ElevenLabs STT
    try:
        transcript = await stt_transcribe_bytes(wav_bytes, filename=filename)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"STT failed: {e}")
    # scoring
    try:
        result = submit_and_score(session_id, transcript)
    except KeyError:
        raise HTTPException(status_code=404, detail="session not found")
    return result

# ----------------------------
# Root
# ----------------------------
@app.get("/")
def root():
    return {"message": "Face Recognition + AI Tutor API is running"}

# ----------------------------
# Run (for dev)
# ----------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
