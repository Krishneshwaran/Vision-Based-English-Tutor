from fastapi import APIRouter, HTTPException, Request, Body
from fastapi.responses import RedirectResponse
from authlib.integrations.base_client import OAuthError
from authlib.integrations.httpx_client import AsyncOAuth2Client
import httpx
from datetime import datetime

from app.core.config import get_settings
from app.core.database import get_database
from app.core.security import create_access_token, verify_token
from app.models.models import User, SetLevelRequest
from app.services.auth import get_or_create_user

router = APIRouter()
settings = get_settings()

# Google OAuth2 configuration
GOOGLE_CLIENT_ID = settings.google_client_id
GOOGLE_CLIENT_SECRET = settings.google_client_secret
GOOGLE_REDIRECT_URI = settings.google_redirect_uri

@router.get("/google/login")
async def google_login(request: Request):
    """Redirect to Google OAuth login"""
    client = AsyncOAuth2Client(
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        redirect_uri=GOOGLE_REDIRECT_URI,
    )

    authorization_url, _ = client.create_authorization_url(
        'https://accounts.google.com/o/oauth2/auth',
        scope=['openid', 'email', 'profile'],
    )

    return RedirectResponse(authorization_url)

@router.get("/google/callback")
async def google_callback(request: Request, code: str, error: str = None):
    """Handle Google OAuth callback"""
    if error:
        print(f"OAuth error: {error}")
        return RedirectResponse(url="http://localhost:3000?error=oauth_failed")

    try:
        client = AsyncOAuth2Client(
            client_id=GOOGLE_CLIENT_ID,
            client_secret=GOOGLE_CLIENT_SECRET,
            redirect_uri=GOOGLE_REDIRECT_URI,
        )

        # Exchange code for token
        token = await client.fetch_token(
            'https://oauth2.googleapis.com/token',
            code=code,
        )

        # Get user info
        async with httpx.AsyncClient() as http_client:
            resp = await http_client.get(
                'https://www.googleapis.com/oauth2/v2/userinfo',
                headers={'Authorization': f'Bearer {token["access_token"]}'}
            )
            user_info = resp.json()

        # Get or create user
        db = await get_database()
        user = await get_or_create_user(db, user_info)

        # Create JWT token
        access_token = create_access_token(data={"sub": user.email})

        # Redirect to frontend with token
        frontend_url = f"http://localhost:3000/auth/callback?token={access_token}&user_id={str(user.id)}&level={user.level or ''}"
        return RedirectResponse(url=frontend_url)

    except Exception as e:
        print(f"OAuth callback failed: {str(e)}")
        import traceback
        traceback.print_exc()
        return RedirectResponse(url="http://localhost:3000?error=callback_failed")

@router.get("/me")
async def get_current_user(request: Request):
    """Get current user info from JWT token"""
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = auth_header.split(" ")[1]
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    print(f"Getting current user for: {payload.get('sub')}")  # Debug

    db = await get_database()
    user = await db.users.find_one({"email": payload["sub"]})
    if not user:
        print(f"User not found for email: {payload['sub']}")  # Debug
        raise HTTPException(status_code=404, detail="User not found")

    return User(**user)

@router.post("/set-level")
async def set_user_level(request: Request, level_data: SetLevelRequest):
    """Set user English level after first login"""
    level = level_data.level

    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization header")

    token = auth_header.split(" ")[1]
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    print(f"Setting level for user: {payload.get('sub')}")  # Debug
    print(f"Full token payload: {payload}")  # Debug

    db = await get_database()

    # Debug: Show all users
    all_users = await db.users.find({}, {"email": 1, "_id": 1}).to_list(length=None)
    print(f"All users in DB: {[(u.get('email'), str(u.get('_id'))) for u in all_users]}")  # Debug

    # First try to find user by email
    user = await db.users.find_one({"email": payload["sub"]})
    print(f"User lookup by email result: {user is not None}")  # Debug
    if user:
        print(f"Found user email: {user.get('email')}")  # Debug
    if user:
        print(f"Found user email: {user.get('email')}")  # Debug

    if not user:
        # Try to find by user_id if available
        user_id = payload.get("user_id")
        if user_id:
            print(f"Trying lookup by user_id: {user_id}")  # Debug
            try:
                from bson import ObjectId
                user = await db.users.find_one({"_id": ObjectId(user_id)})
                print(f"User lookup by user_id result: {user is not None}")  # Debug
            except Exception as e:
                print(f"Error looking up by user_id: {e}")  # Debug

    if not user:
        print(f"No user found with email: {payload['sub']} or user_id: {payload.get('user_id')}")  # Debug
        raise HTTPException(status_code=404, detail="User not found")

    # Update user level
    result = await db.users.update_one(
        {"_id": user["_id"]},
        {"$set": {"level": level}}
    )

    print(f"Update result: {result.modified_count} documents modified")  # Debug

    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="User not found")

    return {"message": "Level set successfully"}

@router.get("/profile")
async def get_user_profile(request: Request):
    """Get comprehensive user profile with statistics across all levels"""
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

    # Define curriculum requirements for each level
    curriculum_requirements = {
        "beginner": ["nouns_basics", "pronouns_basics", "present_simple", "numbers_time"],
        "intermediate": ["past_tenses", "future_plans", "giving_directions", "food_and_restaurants", "travel"],
        "advanced": ["idioms", "formal_business_english", "debate_topics", "literary_analysis", "passive_voice"]
    }

    # Get all user level documents
    user_levels = await db.user_levels.find({"user_id": str(user["_id"])}).to_list(length=None)

    # Calculate statistics
    profile_stats = {
        "user_id": str(user["_id"]),
        "email": user["email"],
        "name": user.get("name", ""),
        "current_level": user.get("level", "beginner"),
        "levels": {},
        "total_lessons_completed": 0,
        "total_activities_completed": 0,
        "overall_progress": 0,
        "created_at": user.get("created_at"),
        "last_active": user.get("last_active")
    }

    level_order = ["beginner", "intermediate", "advanced"]
    total_levels = len(level_order)

    for level_doc in user_levels:
        level_name = level_doc["level"]
        lessons = level_doc.get("lessons", {})

        # Get required topics for this level
        required_topics = curriculum_requirements.get(level_name, [])
        total_required_topics = len(required_topics)

        level_stats = {
            "level_name": level_name,
            "total_required_topics": total_required_topics,
            "completed_topics": 0,
            "total_lessons": len(lessons),
            "completed_lessons": 0,
            "total_activities": 0,
            "completed_activities": 0,
            "lesson_details": [],
            "completion_percentage": 0,
            "topics_progress": {}
        }

        # Initialize topic progress
        for topic in required_topics:
            level_stats["topics_progress"][topic] = {
                "is_completed": False,
                "exists": topic in lessons
            }

        for module_id, lesson_data in lessons.items():
            lesson_completed = lesson_data.get("is_completed", False)
            activities = lesson_data.get("activities", [])

            # Update topic progress if this lesson corresponds to a required topic
            if module_id in level_stats["topics_progress"]:
                level_stats["topics_progress"][module_id]["is_completed"] = lesson_completed

            lesson_detail = {
                "module_id": module_id,
                "title": lesson_data.get("title", f"Lesson {module_id}"),
                "is_completed": lesson_completed,
                "completed_at": lesson_data.get("completed_at"),
                "total_activities": len(activities),
                "completed_activities": sum(1 for act in activities if act.get("is_completed", False)),
                "activities": []
            }

            # Add activity details
            for i, activity in enumerate(activities):
                activity_detail = {
                    "index": i,
                    "title": activity.get("title", activity.get("question", f"Activity {i+1}")),
                    "type": activity.get("type", "unknown"),
                    "is_completed": activity.get("is_completed", False),
                    "user_input": activity.get("user_input"),
                    "validation_result": activity.get("validation_result")
                }
                lesson_detail["activities"].append(activity_detail)

            level_stats["lesson_details"].append(lesson_detail)

            if lesson_completed:
                level_stats["completed_lessons"] += 1
                profile_stats["total_lessons_completed"] += 1

            level_stats["total_activities"] += len(activities)
            level_stats["completed_activities"] += lesson_detail["completed_activities"]
            profile_stats["total_activities_completed"] += lesson_detail["completed_activities"]

        # Calculate completed topics
        level_stats["completed_topics"] = sum(1 for topic in level_stats["topics_progress"].values() if topic["is_completed"])

        # Calculate level completion percentage based on required topics
        if total_required_topics > 0:
            level_stats["completion_percentage"] = (level_stats["completed_topics"] / total_required_topics) * 100

        profile_stats["levels"][level_name] = level_stats

    # Calculate overall progress based on curriculum completion
    completed_levels = 0
    for level in level_order:
        if level in profile_stats["levels"]:
            level_data = profile_stats["levels"][level]
            if level_data["completed_topics"] == level_data["total_required_topics"]:
                completed_levels += 1

    if total_levels > 0:
        profile_stats["overall_progress"] = (completed_levels / total_levels) * 100

    return profile_stats
