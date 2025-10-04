from fastapi import APIRouter, HTTPException, Request
from typing import List
from bson import ObjectId
from datetime import datetime

from app.core.database import get_database
from app.core.security import verify_token
from app.models.models import Progress

router = APIRouter()

@router.get("/")
async def get_user_progress(request: Request, limit: int = 20):
    """Get user's progress history"""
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

    progress_cursor = db.progress.find({"user_id": user["_id"]}).sort("completed_at", -1).limit(limit)
    progress_list = await progress_cursor.to_list(length=limit)

    return [Progress(**progress) for progress in progress_list]

@router.get("/stats")
async def get_user_stats(request: Request):
    """Get user progress statistics"""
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

    # Get statistics from UserLevel documents
    user_level_doc = await db.user_levels.find_one({
        "user_id": str(user["_id"]),
        "level": user.get("level", "beginner")
    })

    completed_modules = []
    total_lessons = 0
    completed_lessons_count = 0

    if user_level_doc:
        lessons = user_level_doc.get("lessons", {})
        total_lessons = len(lessons)
        completed_lessons_count = sum(1 for lesson in lessons.values() if lesson.get("is_completed", False))
        completed_modules = [module_id for module_id, lesson in lessons.items() if lesson.get("is_completed", False)]

    # Get average score from progress records (for backward compatibility)
    pipeline = [
        {"$match": {"user_id": user["_id"]}},
        {"$group": {"_id": None, "avg_score": {"$avg": "$score"}}}
    ]
    avg_score_result = await db.progress.aggregate(pipeline).to_list(length=1)
    avg_score = avg_score_result[0]["avg_score"] if avg_score_result else 0

    return {
        "total_lessons": total_lessons,
        "completed_lessons": completed_lessons_count,
        "total_progress_entries": await db.progress.count_documents({"user_id": user["_id"]}),
        "completed_modules": completed_modules,
        "average_score": round(avg_score, 2),
        "completion_rate": round((completed_lessons_count / total_lessons * 100), 2) if total_lessons > 0 else 0
    }

@router.post("/activity/{lesson_id}")
async def update_activity_progress(lesson_id: str, request: Request):
    """Update progress for a specific activity"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = auth_header.split(" ")[1]
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    # Get activity_id from request body
    request_data = await request.json()
    activity_id = request_data.get("activity_id")
    if not activity_id:
        raise HTTPException(status_code=422, detail="activity_id is required")

    db = await get_database()
    user = await db.users.find_one({"email": payload["sub"]})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    # Find progress entry for this lesson
    progress_entry = await db.progress.find_one({
        "user_id": user["_id"],
        "lesson_id": lesson_id
    })

    if not progress_entry:
        # Create new progress entry
        progress_doc = {
            "user_id": user["_id"],
            "lesson_id": lesson_id,
            "completed_at": datetime.utcnow(),
            "score": 0,
            "summary": {"activities_started": True},
            "activities_completed": [activity_id]
        }
        await db.progress.insert_one(progress_doc)
    else:
        # Update existing progress
        activities_completed = progress_entry.get("activities_completed", [])
        if activity_id not in activities_completed:
            activities_completed.append(activity_id)
            await db.progress.update_one(
                {"_id": progress_entry["_id"]},
                {"$set": {"activities_completed": activities_completed}}
            )

    return {"message": "Activity progress updated"}
