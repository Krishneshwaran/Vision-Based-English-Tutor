from pydantic_settings import BaseSettings
from functools import lru_cache
import os
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    # App settings
    app_name: str = "AI English Teacher"
    debug: bool = True
    version: str = "1.0.0"

    # Database
    mongodb_url: str = os.getenv("MONGODB_URL", "mongodb://localhost:27017")
    database_name: str = os.getenv("DATABASE_NAME", "ai_english_teacher")

    # Google OAuth
    google_client_id: str = os.getenv("GOOGLE_CLIENT_ID", "530184097493-fdkodvrdf6bl2ak2l1bs7o9p0md2cg88.apps.googleusercontent.com")
    google_client_secret: str = os.getenv("GOOGLE_CLIENT_SECRET", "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")
    google_redirect_uri: str = os.getenv("GOOGLE_REDIRECT_URI", "http://localhost:8000/auth/google/callback")

    # JWT
    jwt_secret_key: str = os.getenv("JWT_SECRET_KEY", "your-secret-key-here")
    jwt_algorithm: str = "HS256"
    jwt_expiration_hours: int = 24

    # ElevenLabs
    eleven_api_key: str = os.getenv("ELEVEN_API_KEY", "sk_48104dfe91bd4b36d0276aa80ea9d9c0bf9d0cbc3e7ca302")
    eleven_voice_id: str = os.getenv("ELEVEN_VOICE_ID", "JkpEM0J2p7DL32VXnieS")

    # Groq
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")

    class Config:
        env_file = ".env"

@lru_cache()
def get_settings() -> Settings:
    return Settings()
