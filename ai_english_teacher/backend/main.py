from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
import uvicorn
from pathlib import Path
from contextlib import asynccontextmanager

from app.core.config import get_settings
from app.core.database import connect_to_mongo, close_mongo_connection
from app.routers import auth, lessons, progress, face_auth

settings = get_settings()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await connect_to_mongo()
    yield
    # Shutdown
    await close_mongo_connection()

app = FastAPI(
    title=settings.app_name,
    version=settings.version,
    debug=settings.debug,
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:5173"],  # React dev server
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files for audio
audio_dir = Path("audio")
audio_dir.mkdir(exist_ok=True)
app.mount("/audio", StaticFiles(directory="audio"), name="audio")

# Static files for face images
face_images_dir = Path("face_images")
face_images_dir.mkdir(exist_ok=True)
app.mount("/face-images", StaticFiles(directory="face_images"), name="face_images")

# Include routers
app.include_router(auth.router, prefix="/auth", tags=["authentication"])
app.include_router(face_auth.router, prefix="/face", tags=["face-authentication"])
app.include_router(lessons.router, prefix="/lessons", tags=["lessons"])
app.include_router(progress.router, prefix="/progress", tags=["progress"])

@app.get("/")
async def root():
    return {"message": "AI English Teacher API", "version": settings.version}

@app.get("/health")
async def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
