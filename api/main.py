from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from bson.objectid import ObjectId
from pymongo import MongoClient
import os
from face.face_detect import FaceRecognitionSystem
from fastapi.responses import JSONResponse

# ----------------------------
# MongoDB Atlas Connection
# ----------------------------

MONGO_URI = os.getenv("MONGO_URI", "mongodb+srv://krish:krish@study.po9dv.mongodb.net/")
client = MongoClient(MONGO_URI)
db = client["vayadi"]          # change if needed
users_collection = db["users"]        # change if needed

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
# FastAPI App
# ----------------------------

app = FastAPI()

# Enable CORS for Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],  # Vite default
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ----------------------------
# Helper to Convert Mongo User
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

# ----------------------------
# Routes
# ----------------------------

@app.get("/")
def root():
    return {"message": "Face Recognition API running"}

@app.get("/api/facial_scan")
def facial_scan():
    """
    Run face detection, return the name of recognized user
    """
    try:
        system = FaceRecognitionSystem(similarity_threshold=0.55)
        name = system.recognize_face_live()  # returns first recognized user
        system.close()
        return JSONResponse(content={"status": "success", "user": name})
    except Exception as e:
        return JSONResponse(content={"status": "error", "message": str(e)}, status_code=500)

@app.get("/api/users")
def list_users():
    users = users_collection.find({}, {"embedding": 0})  # Exclude embedding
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

# Root
@app.get("/")
def root():
    return {"message": "Face Recognition API is running"}
