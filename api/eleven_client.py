# eleven_client.py
import httpx
from pathlib import Path
import os
import requests
from pydub import AudioSegment
from pydub.playback import play

ELEVEN_API_KEY = 'sk_48104dfe91bd4b36d0276aa80ea9d9c0bf9d0cbc3e7ca302'
VOICE_ID = 'JkpEM0J2p7DL32VXnieS'  # optional default
ELEVEN_BASE = 'https://api.elevenlabs.io/v1'
HEADERS = {
    "Accept": "audio/mpeg",
    "Content-Type": "application/json",
    "xi-api-key": ELEVEN_API_KEY
}

# Emotion tags
AUDIO_TAGS = {
    "whisper": "[whispering]",
    "angry": "[angry]",
    "shout": "[shouting]",
    "sad": "[sad]",
    "laugh": "[laughing]",
    "excited": "[excited]",
}

def play_audio(file_path):
    try:
        audio = AudioSegment.from_file(file_path, format="mp3")
        play(audio)
    except Exception as e:
        print("Playback Error:", e)

def tts_synthesize(text: str, emotion: str = None, out_file: str = "output.mp3",
                   stability: float = 0.5, similarity_boost: float = 0.75,
                   style: float = 0.0, speed: float = 1.0, use_speaker_boost: bool = True):
    """
    Convert text → speech using ElevenLabs and optionally play audio.
    """
    if not ELEVEN_API_KEY:
        raise RuntimeError("Please set ELEVEN_API_KEY env var")

    if emotion in AUDIO_TAGS:
        text = f"{AUDIO_TAGS[emotion]} {text}"

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{VOICE_ID}"
    headers = {
        "Accept": "audio/mpeg",
        "Content-Type": "application/json",
        "xi-api-key": ELEVEN_API_KEY
    }
    payload = {
        "text": text,
        "model_id": "eleven_v3",
        "voice_settings": {
            "stability": stability,
            "similarity_boost": similarity_boost,
            "style": style,
            "use_speaker_boost": use_speaker_boost,
            "speed": speed
        }
    }

    response = requests.post(url, json=payload, headers=headers, timeout=60)
    if response.ok:
        with open(out_file, "wb") as f:
            f.write(response.content)
        print(f"Audio saved: {out_file}")
        # Optional playback for testing
        # play_audio(out_file)
        return out_file
    else:
        raise RuntimeError(f"TTS failed: {response.status_code} {response.text}")


# STT - audio -> text
async def stt_transcribe_bytes(audio_bytes: bytes, filename: str = "audio.wav") -> str:
    """
    Call ElevenLabs Speech-to-Text endpoint. Accepts various audio types (we send WAV/MP3).
    Returns plain transcript text.
    """
    url = f"{ELEVEN_BASE}/speech-to-text"
    files = {"file": (filename, audio_bytes, "application/octet-stream")}
    async with httpx.AsyncClient(timeout=120) as client:
        res = await client.post(url, headers=HEADERS, files=files)
    res.raise_for_status()
    data = res.json()
    # ElevenLabs response contains text in a field — we assume 'text' or 'transcript'; adjust if their real API differs.
    # Use best effort extraction:
    if isinstance(data, dict):
        # common field
        text = data.get("text") or data.get("transcript") or ""
        if not text:
            # If response includes segments
            if "results" in data and isinstance(data["results"], list) and data["results"]:
                # join segment texts
                text = " ".join([seg.get("text", "") for seg in data["results"]])
    else:
        text = str(data)
    return text or ""
