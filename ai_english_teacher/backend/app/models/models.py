from pydantic import BaseModel, Field, BeforeValidator, model_validator
from typing import Optional, List, Dict, Any, Annotated
from datetime import datetime
from bson import ObjectId

def validate_object_id(v: Any) -> ObjectId:
    if isinstance(v, ObjectId):
        return v
    if isinstance(v, str) and ObjectId.is_valid(v):
        return ObjectId(v)
    raise ValueError("Invalid ObjectId")

PyObjectId = Annotated[ObjectId, BeforeValidator(validate_object_id)]

# User Model
class User(BaseModel):
    id: Optional[str] = None
    google_id: Optional[str] = None  # Optional for face recognition users
    email: Optional[str] = None  # Optional for face recognition users
    name: str
    picture: Optional[str] = None
    level: Optional[str] = None  # beginner, intermediate, advanced
    face_encodings: List[Dict[str, Any]] = []  # Store multiple face encodings for better recognition
    profile_image: Optional[str] = None  # Filename of profile image (legacy)
    profile_image_data: Optional[str] = None  # Base64 encoded image data
    auth_method: str = "google"  # "google" or "face"
    created_at: datetime = Field(default_factory=datetime.utcnow)
    last_login: datetime = Field(default_factory=datetime.utcnow)

    model_config = {
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }

    @model_validator(mode='before')
    @classmethod
    def convert_object_ids(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # Convert _id to id
            if '_id' in data:
                data['id'] = str(data['_id'])
        return data

# Progress Model
class Progress(BaseModel):
    id: Optional[PyObjectId] = Field(alias="_id")
    user_id: PyObjectId
    lesson_id: str
    completed_at: datetime = Field(default_factory=datetime.utcnow)
    score: Optional[float] = None
    summary: Dict[str, Any] = {}  # Store lesson summary for AI to continue
    activities_completed: List[str] = []

    model_config = {
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }

# UserLevel Model - One document per user per level
class UserLevel(BaseModel):
    id: Optional[str] = None
    user_id: str
    level: str  # beginner, intermediate, advanced
    lessons: Dict[str, Dict[str, Any]] = {}  # module_id -> lesson_data
    progress: Dict[str, Any] = {}  # Overall progress data
    ai_analysis: Dict[str, Any] = {}  # Current AI analysis
    created_at: datetime = Field(default_factory=datetime.utcnow)
    updated_at: datetime = Field(default_factory=datetime.utcnow)

    model_config = {
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }

    @model_validator(mode='before')
    @classmethod
    def convert_object_ids(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # Convert _id to id
            if '_id' in data:
                data['id'] = str(data['_id'])
            # Convert user_id ObjectId to string
            if 'user_id' in data and isinstance(data['user_id'], ObjectId):
                data['user_id'] = str(data['user_id'])
        return data

# Lesson Model (for backward compatibility)
class Lesson(BaseModel):
    id: Optional[str] = None
    user_id: str
    level: str
    title: str  # Changed from topic to match AI service output
    content: str  # Concatenated lesson content as string
    definition: Optional[str] = None  # Curriculum lesson definition
    explanation: Optional[str] = None  # Detailed explanation
    examples: Optional[List[str]] = None  # Example sentences/phrases
    usage_patterns: Optional[List[str]] = None  # Common usage patterns
    activities: List[Dict[str, Any]]  # Unique activities for this user
    created_at: datetime = Field(default_factory=datetime.utcnow)
    is_completed: bool = False
    module_id: Optional[str] = None  # Curriculum module ID
    order: Optional[int] = None  # Module order
    audio_urls: Optional[Dict[str, Any]] = {}

    model_config = {
        "arbitrary_types_allowed": True,
        "json_encoders": {ObjectId: str}
    }

    @model_validator(mode='before')
    @classmethod
    def convert_object_ids(cls, data: Any) -> Any:
        if isinstance(data, dict):
            # Convert _id to id
            if '_id' in data:
                data['id'] = str(data['_id'])
            # Convert user_id ObjectId to string
            if 'user_id' in data and isinstance(data['user_id'], ObjectId):
                data['user_id'] = str(data['user_id'])
        return data

# Token Models
class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

# Google OAuth Models
class GoogleUser(BaseModel):
    id: str
    email: str
    name: str
    picture: Optional[str] = None

# Request Models
class SetLevelRequest(BaseModel):
    level: str = Field(..., description="User's English level", pattern="^(beginner|intermediate|advanced)$")
