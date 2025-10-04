from datetime import datetime
from app.models.models import User

async def get_or_create_user(db, user_info: dict) -> User:
    """Get existing user or create new one from Google OAuth info"""
    google_id = user_info.get("id")
    email = user_info.get("email")
    name = user_info.get("name")
    picture = user_info.get("picture")

    # Try to find existing user
    existing_user = await db.users.find_one({"google_id": google_id})
    if existing_user:
        # Update last login
        await db.users.update_one(
            {"google_id": google_id},
            {"$set": {"last_login": datetime.utcnow()}}
        )
        return User(**existing_user)

    # Create new user
    user_data = {
        "google_id": google_id,
        "email": email,
        "name": name,
        "picture": picture,
        "level": None,  # Will be set after first login
        "created_at": datetime.utcnow(),
        "last_login": datetime.utcnow()
    }

    result = await db.users.insert_one(user_data)
    user_data["_id"] = result.inserted_id

    return User(**user_data)
