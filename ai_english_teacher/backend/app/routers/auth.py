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
