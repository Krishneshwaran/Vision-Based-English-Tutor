import os
import httpx
from pathlib import Path
from typing import Dict, Any

from app.core.config import get_settings

settings = get_settings()

class ElevenLabsService:
    def __init__(self):
        self.api_key = settings.eleven_api_key
        self.voice_id = settings.eleven_voice_id
        self.base_url = "https://api.elevenlabs.io/v1"
        self.headers = {
            "Accept": "audio/mpeg",
            "Content-Type": "application/json",
            "xi-api-key": self.api_key
        }
        self.audio_dir = Path("audio")
        self.audio_dir.mkdir(exist_ok=True)

    async def generate_lesson_audio(self, lesson_content: Dict[str, Any]) -> Dict[str, str]:
        """Generate audio files for lesson content"""
        audio_urls = {}

        try:
            # Generate audio for explanation
            if "explanation" in lesson_content:
                explanation_audio = await self._text_to_speech(
                    lesson_content["explanation"],
                    filename=f"explanation_{hash(lesson_content['explanation']) % 10000}.mp3"
                )
                audio_urls["explanation"] = f"/audio/{explanation_audio}"

            # Generate audio for dialogue
            if "dialogue" in lesson_content:
                dialogue_audio = await self._text_to_speech(
                    lesson_content["dialogue"],
                    filename=f"dialogue_{hash(lesson_content['dialogue']) % 10000}.mp3"
                )
                audio_urls["dialogue"] = f"/audio/{dialogue_audio}"

            # Generate audio for examples
            if "examples" in lesson_content and isinstance(lesson_content["examples"], list):
                examples_audio = []
                for i, example in enumerate(lesson_content["examples"][:3]):  # Limit to 3 examples
                    example_audio = await self._text_to_speech(
                        example,
                        filename=f"example_{i}_{hash(example) % 10000}.mp3"
                    )
                    examples_audio.append(f"/audio/{example_audio}")
                audio_urls["examples"] = examples_audio

        except Exception as e:
            print(f"Error generating lesson audio: {e}")
            return {}

        return audio_urls

    async def _text_to_speech(self, text: str, filename: str, emotion: str = None) -> str:
        """Convert text to speech using ElevenLabs"""
        if not self.api_key:
            raise RuntimeError("ElevenLabs API key not configured")

        # Add emotion tags if specified
        emotion_tags = {
            "excited": "[excited]",
            "sad": "[sad]",
            "angry": "[angry]",
            "whisper": "[whispering]"
        }

        if emotion and emotion in emotion_tags:
            text = f"{emotion_tags[emotion]} {text}"

        url = f"{self.base_url}/text-to-speech/{self.voice_id}"
        payload = {
            "text": text,
            "model_id": "eleven_v3",
            "voice_settings": {
                "stability": 0.5,
                "similarity_boost": 0.75,
                "style": 0.0,
                "use_speaker_boost": True,
                "speed": 1.0
            }
        }

        async with httpx.AsyncClient(timeout=60) as client:
            response = await client.post(url, json=payload, headers=self.headers)

        if response.status_code != 200:
            raise RuntimeError(f"TTS failed: {response.status_code} {response.text}")

        # Save audio file
        file_path = self.audio_dir / filename
        with open(file_path, "wb") as f:
            f.write(response.content)

        return filename

    async def speech_to_text(self, audio_bytes: bytes, filename: str = "audio.wav") -> str:
        """Convert speech to text using ElevenLabs"""
        url = f"{self.base_url}/speech-to-text"
        files = {"file": (filename, audio_bytes, "application/octet-stream")}

        async with httpx.AsyncClient(timeout=120) as client:
            response = await client.post(url, headers=self.headers, files=files)

        response.raise_for_status()
        data = response.json()

        # Extract text from response
        if isinstance(data, dict):
            text = data.get("text") or data.get("transcript") or ""
            if not text and "results" in data and isinstance(data["results"], list) and data["results"]:
                text = " ".join([seg.get("text", "") for seg in data["results"]])
        else:
            text = str(data)

        return text or ""

# Global instance
tts_service = ElevenLabsService()
