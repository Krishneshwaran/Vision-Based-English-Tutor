from fastapi import APIRouter, HTTPException, Request
from typing import List, Dict, Any
from bson import ObjectId
from datetime import datetime

from app.core.database import get_database
from app.core.security import verify_token
from app.models.models import Lesson, User, UserLevel
from app.services.ai_lessons import ai_lesson_generator
from app.services.elevenlabs import tts_service

router = APIRouter()

@router.get("/generate")
async def generate_lesson(request: Request, module_id: str = None):
    """Generate a new lesson for the authenticated user"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = auth_header.split(" ")[1]
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    db = await get_database()

    # Get user
    user = await db.users.find_one({"email": payload["sub"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if not user.get("level"):
        raise HTTPException(status_code=400, detail="User level not set. Please set your level first.")

    # Get or create UserLevel document
    user_level_doc = await db.user_levels.find_one({
        "user_id": str(user["_id"]),
        "level": user["level"]
    })

    if not user_level_doc:
        # Create new UserLevel document
        user_level_doc = {
            "user_id": str(user["_id"]),
            "level": user["level"],
            "lessons": {},
            "progress": {},
            "ai_analysis": {},
            "created_at": datetime.utcnow(),
            "updated_at": datetime.utcnow()
        }
        result = await db.user_levels.insert_one(user_level_doc)
        user_level_doc["_id"] = result.inserted_id

    # Get existing progress data for AI analysis
    user_progress = []
    if "lessons" in user_level_doc:
        for module_id_key, lesson_data in user_level_doc["lessons"].items():
            if lesson_data.get("is_completed"):
                user_progress.append({
                    "lesson_id": f"{user['level']}_{module_id_key}",
                    "module_id": module_id_key,
                    "completed": True,
                    "score": lesson_data.get("score", 0)
                })

    # Generate lesson
    try:
        lesson_data = ai_lesson_generator.generate_lesson(user["level"], module_id, user_progress)
    except Exception as e:
        print(f"Lesson generation failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate lesson content")

    # Add lesson to UserLevel document
    module_id_to_use = module_id or lesson_data.get("module_id", "unknown")
    lesson_data["created_at"] = datetime.utcnow()
    lesson_data["is_completed"] = False

    await db.user_levels.update_one(
        {"_id": user_level_doc["_id"]},
        {
            "$set": {
                f"lessons.{module_id_to_use}": lesson_data,
                "ai_analysis": lesson_data.get("ai_analysis", {}),
                "updated_at": datetime.utcnow()
            }
        }
    )

    # Generate TTS for lesson content
    try:
        tts_audio_urls = await tts_service.generate_lesson_audio(lesson_data)
        await db.user_levels.update_one(
            {"_id": user_level_doc["_id"]},
            {"$set": {f"lessons.{module_id_to_use}.audio_urls": tts_audio_urls}}
        )
        lesson_data["audio_urls"] = tts_audio_urls
    except Exception as e:
        print(f"TTS generation failed: {e}")
        lesson_data["audio_urls"] = {}

    # Return lesson data with ID for frontend compatibility
    lesson_data["id"] = f"{user['level']}_{module_id_to_use}"
    lesson_data["user_id"] = str(user["_id"])
    lesson_data["level"] = user["level"]
    lesson_data["module_id"] = module_id_to_use

    # Create content field from explanation and examples for backward compatibility
    content_parts = []
    if lesson_data.get("explanation"):
        content_parts.append(lesson_data["explanation"])
    if lesson_data.get("examples"):
        content_parts.append("Examples:")
        content_parts.extend(lesson_data["examples"])
    lesson_data["content"] = "\n\n".join(content_parts)

    # Ensure all required fields are present
    required_fields = ["title", "content", "activities", "created_at", "is_completed"]
    for field in required_fields:
        if field not in lesson_data:
            print(f"Missing required field: {field}, lesson_data keys: {list(lesson_data.keys())}")
            raise HTTPException(status_code=500, detail=f"Missing required field: {field}")

    lesson_obj = Lesson(**lesson_data)
    
    # Add confirmation fields to response
    response_data = lesson_obj.dict()
    response_data["is_confirmed"] = lesson_data.get("is_confirmed", False)
    response_data["confirmation_content"] = lesson_data.get("confirmation_content", {})
    
    return response_data

@router.get("/")
async def get_user_lessons(request: Request, limit: int = 10, module_id: str = None):
    """Get user's lessons"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = auth_header.split(" ")[1]
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    db = await get_database()
    user = await db.users.find_one({"email": payload["sub"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Get UserLevel document
    user_level_doc = await db.user_levels.find_one({
        "user_id": str(user["_id"]),
        "level": user.get("level", "beginner")
    })

    if not user_level_doc:
        return []

    lessons = []
    user_lessons = user_level_doc.get("lessons", {})

    # Filter by module_id if provided
    if module_id:
        if module_id in user_lessons:
            lesson_data = user_lessons[module_id].copy()  # Make a copy to avoid modifying stored data
            lesson_data["id"] = f"{user['level']}_{module_id}"
            lesson_data["user_id"] = str(user["_id"])
            lesson_data["level"] = user["level"]
            lesson_data["module_id"] = module_id
            
            # Create content field from explanation and examples if missing
            if "content" not in lesson_data:
                content_parts = []
                if lesson_data.get("explanation"):
                    content_parts.append(lesson_data["explanation"])
                if lesson_data.get("examples"):
                    content_parts.append("Examples:")
                    content_parts.extend(lesson_data["examples"])
                lesson_data["content"] = "\n\n".join(content_parts)
            
            # Ensure all required fields are present
            required_fields = ["title", "content", "activities", "created_at", "is_completed"]
            missing_fields = []
            for field in required_fields:
                if field not in lesson_data:
                    missing_fields.append(field)
            
            if missing_fields:
                raise HTTPException(status_code=500, detail=f"Lesson data is corrupted - missing fields: {missing_fields}")
            
            lesson_obj = Lesson(**lesson_data)
            
            # Add confirmation fields to response
            response_data = lesson_obj.dict()
            response_data["is_confirmed"] = lesson_data.get("is_confirmed", False)
            response_data["confirmation_content"] = lesson_data.get("confirmation_content", {})
            
            lessons.append(response_data)
    else:
        # Return all lessons
        for module_id_key, stored_lesson_data in user_lessons.items():
            lesson_data = stored_lesson_data.copy()  # Make a copy to avoid modifying stored data
            lesson_data["id"] = f"{user['level']}_{module_id_key}"
            lesson_data["user_id"] = str(user["_id"])
            lesson_data["level"] = user["level"]
            lesson_data["module_id"] = module_id_key
            
            # Create content field from explanation and examples if missing
            if "content" not in lesson_data:
                content_parts = []
                if lesson_data.get("explanation"):
                    content_parts.append(lesson_data["explanation"])
                if lesson_data.get("examples"):
                    content_parts.append("Examples:")
                    content_parts.extend(lesson_data["examples"])
                lesson_data["content"] = "\n\n".join(content_parts)
            
            # Ensure all required fields are present
            required_fields = ["title", "content", "activities", "created_at", "is_completed"]
            missing_fields = []
            for field in required_fields:
                if field not in lesson_data:
                    missing_fields.append(field)
            
            if missing_fields:
                print(f"Skipping lesson {module_id_key} due to missing fields: {missing_fields}")
                continue  # Skip this lesson instead of failing
            
            lesson_obj = Lesson(**lesson_data)
            
            # Add confirmation fields to response
            response_data = lesson_obj.dict()
            response_data["is_confirmed"] = lesson_data.get("is_confirmed", False)
            response_data["confirmation_content"] = lesson_data.get("confirmation_content", {})
            
            lessons.append(response_data)

    # Sort by creation date and limit
    lessons.sort(key=lambda x: x.created_at, reverse=True)
    return lessons[:limit]

@router.get("/{lesson_id}")
async def get_lesson(lesson_id: str, request: Request):
    """Get specific lesson"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = auth_header.split(" ")[1]
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    db = await get_database()
    user = await db.users.find_one({"email": payload["sub"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Parse lesson_id to extract level and module_id
    # Format: {level}_{module_id}
    parts = lesson_id.split('_', 1)
    if len(parts) != 2:
        raise HTTPException(status_code=400, detail="Invalid lesson ID format")

    level, module_id = parts

    # Get UserLevel document
    user_level_doc = await db.user_levels.find_one({
        "user_id": str(user["_id"]),
        "level": level
    })

    if not user_level_doc or module_id not in user_level_doc.get("lessons", {}):
        raise HTTPException(status_code=404, detail="Lesson not found")

    lesson_data = user_level_doc["lessons"][module_id]
    lesson_data["id"] = lesson_id
    lesson_data["user_id"] = str(user["_id"])
    lesson_data["level"] = level
    lesson_data["module_id"] = module_id

    # Create content field from explanation and examples if missing
    if "content" not in lesson_data:
        content_parts = []
        if lesson_data.get("explanation"):
            content_parts.append(lesson_data["explanation"])
        if lesson_data.get("examples"):
            content_parts.append("Examples:")
            content_parts.extend(lesson_data["examples"])
        lesson_data["content"] = "\n\n".join(content_parts)

    lesson_obj = Lesson(**lesson_data)
    
    # Add confirmation fields to response
    response_data = lesson_obj.dict()
    response_data["is_confirmed"] = lesson_data.get("is_confirmed", False)
    response_data["confirmation_content"] = lesson_data.get("confirmation_content", {})
    
    return response_data

async def _check_level_progression(db, user, current_level: str) -> Dict[str, Any]:
    """Check if user should advance to next level and handle progression"""

    # Define level progression order
    level_order = ["beginner", "intermediate", "advanced"]

    # Define required topics for each level
    curriculum_requirements = {
        "beginner": ["nouns_basics", "pronouns_basics", "present_simple", "numbers_time"],
        "intermediate": ["past_tenses", "future_plans", "giving_directions", "food_and_restaurants", "travel"],
        "advanced": ["idioms", "formal_business_english", "debate_topics", "literary_analysis", "passive_voice"]
    }

    # Get current level document
    user_level_doc = await db.user_levels.find_one({
        "user_id": str(user["_id"]),
        "level": current_level
    })

    if not user_level_doc:
        return None

    lessons = user_level_doc.get("lessons", {})

    # Get required topics for current level
    required_topics = curriculum_requirements.get(current_level, [])
    if not required_topics:
        return None

    # Check if all required topics are completed
    completed_required_topics = 0
    for topic in required_topics:
        if topic in lessons and lessons[topic].get("is_completed", False):
            completed_required_topics += 1

    all_topics_completed = completed_required_topics == len(required_topics)

    # Check if user has completed all required topics
    if all_topics_completed:
        current_level_index = level_order.index(current_level) if current_level in level_order else -1

        if current_level_index >= 0 and current_level_index < len(level_order) - 1:
            # Advance to next level
            next_level = level_order[current_level_index + 1]

            # Create new UserLevel document for next level
            new_user_level = {
                "user_id": str(user["_id"]),
                "level": next_level,
                "lessons": {},
                "created_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }

            await db.user_levels.insert_one(new_user_level)

            # Update user's current level
            await db.users.update_one(
                {"_id": user["_id"]},
                {"$set": {"level": next_level}}
            )

            return {
                "level_advanced": True,
                "new_level": next_level,
                "message": f"Congratulations! You've completed all {current_level} topics and advanced to {next_level.capitalize()} level!"
            }

        elif current_level == "advanced":
            # User completed the final level - redirect to dashboard
            await db.users.update_one(
                {"_id": user["_id"]},
                {"$set": {"level": "completed"}}
            )

            return {
                "level_completed": True,
                "message": "🎉 Congratulations! You've completed all levels! Redirecting to dashboard...",
                "redirect_to": "dashboard"
            }

    return None

@router.post("/{lesson_id}/complete")
async def complete_lesson(lesson_id: str, request: Request):
    """Mark lesson as completed"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = auth_header.split(" ")[1]
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    db = await get_database()
    user = await db.users.find_one({"email": payload["sub"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Parse lesson_id to extract level and module_id
    parts = lesson_id.split('_', 1)
    if len(parts) != 2:
        raise HTTPException(status_code=400, detail="Invalid lesson ID format")

    level, module_id = parts

    # Get UserLevel document
    user_level_doc = await db.user_levels.find_one({
        "user_id": str(user["_id"]),
        "level": level
    })

    if not user_level_doc or module_id not in user_level_doc.get("lessons", {}):
        raise HTTPException(status_code=404, detail="Lesson not found")

    # Update lesson as completed
    await db.user_levels.update_one(
        {"_id": user_level_doc["_id"]},
        {
            "$set": {
                f"lessons.{module_id}.is_completed": True,
                f"lessons.{module_id}.completed_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
        }
    )

    # Check for level progression
    progression_result = await _check_level_progression(db, user, level)

    response = {"message": "Lesson completed successfully"}
    if progression_result:
        response.update(progression_result)

    return response

@router.post("/validate-activity")
async def validate_activity(request: Request, data: dict):
    """Validate user input for an activity"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = auth_header.split(" ")[1]
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    activity_id = data.get("activity_id")
    user_input = data.get("user_input")

    if not activity_id or not user_input:
        raise HTTPException(status_code=400, detail="Activity ID and user input are required")

    db = await get_database()
    user = await db.users.find_one({"email": payload["sub"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Parse activity_id to extract lesson info
    # Format: {level}_{module_id}_exercise_{index}
    parts = activity_id.split('_exercise_')
    if len(parts) != 2:
        raise HTTPException(status_code=400, detail="Invalid activity ID format")

    lesson_part = parts[0]  # {level}_{module_id}
    lesson_parts = lesson_part.split('_', 1)
    if len(lesson_parts) != 2:
        raise HTTPException(status_code=400, detail="Invalid lesson ID format")

    level, module_id = lesson_parts

    # Get UserLevel document
    user_level_doc = await db.user_levels.find_one({
        "user_id": str(user["_id"]),
        "level": level
    })

    if not user_level_doc or module_id not in user_level_doc.get("lessons", {}):
        raise HTTPException(status_code=404, detail="Lesson not found")

    lesson_data = user_level_doc["lessons"][module_id]
    activities = lesson_data.get("activities", [])

    # Find the activity
    activity_index = int(parts[1])
    if activity_index >= len(activities):
        raise HTTPException(status_code=404, detail="Activity not found")

    activity = activities[activity_index]

    # Validate the input
    try:
        result = ai_lesson_generator.validate_activity_input(activity_id, user_input, activity)

        # Store user answer in the lesson document
        await db.user_levels.update_one(
            {"_id": user_level_doc["_id"]},
            {
                "$set": {
                    f"lessons.{module_id}.activities.{activity_index}.user_input": user_input,
                    f"lessons.{module_id}.activities.{activity_index}.validation_result": {
                        "is_valid": result["is_valid"],
                        "feedback": result["feedback"],
                        "validated_at": datetime.utcnow()
                    },
                    f"lessons.{module_id}.activities.{activity_index}.is_completed": result["is_valid"],
                    "updated_at": datetime.utcnow()
                }
            }
        )

        return {
            "is_valid": result["is_valid"],
            "feedback": result["feedback"]
        }
    except Exception as e:
        print(f"Activity validation failed: {e}")
        raise HTTPException(status_code=500, detail="Failed to validate activity")

@router.get("/{lesson_id}/confirmation")
async def get_lesson_confirmation(lesson_id: str, request: Request):
    """Get confirmation status for a lesson"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = auth_header.split(" ")[1]
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    db = await get_database()
    user = await db.users.find_one({"email": payload["sub"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Parse lesson_id to extract level and module_id
    parts = lesson_id.split('_', 1)
    if len(parts) != 2:
        raise HTTPException(status_code=400, detail="Invalid lesson ID format")

    level, module_id = parts

    # Get UserLevel document
    user_level_doc = await db.user_levels.find_one({
        "user_id": str(user["_id"]),
        "level": level
    })

    if not user_level_doc or module_id not in user_level_doc.get("lessons", {}):
        raise HTTPException(status_code=404, detail="Lesson not found")

    lesson_data = user_level_doc["lessons"][module_id]
    is_confirmed = lesson_data.get("is_confirmed", False)
    confirmation_content = lesson_data.get("confirmation_content", {})

    return {
        "lesson_id": lesson_id,
        "is_confirmed": is_confirmed,
        "confirmation_content": confirmation_content
    }

@router.post("/{lesson_id}/confirmation")
async def confirm_lesson(lesson_id: str, request: Request):
    """Mark a lesson as confirmed by the user"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = auth_header.split(" ")[1]
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    db = await get_database()
    user = await db.users.find_one({"email": payload["sub"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Parse lesson_id to extract level and module_id
    parts = lesson_id.split('_', 1)
    if len(parts) != 2:
        raise HTTPException(status_code=400, detail="Invalid lesson ID format")

    level, module_id = parts

    # Get UserLevel document
    user_level_doc = await db.user_levels.find_one({
        "user_id": str(user["_id"]),
        "level": level
    })

    if not user_level_doc or module_id not in user_level_doc.get("lessons", {}):
        raise HTTPException(status_code=404, detail="Lesson not found")

    # Mark lesson as confirmed
    await db.user_levels.update_one(
        {"_id": user_level_doc["_id"]},
        {
            "$set": {
                f"lessons.{module_id}.is_confirmed": True,
                f"lessons.{module_id}.confirmed_at": datetime.utcnow(),
                "updated_at": datetime.utcnow()
            }
        }
    )

    return {
        "lesson_id": lesson_id,
        "is_confirmed": True,
        "message": "Lesson confirmed successfully"
    }
