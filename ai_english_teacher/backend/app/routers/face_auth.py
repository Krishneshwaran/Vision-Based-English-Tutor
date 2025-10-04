from fastapi import APIRouter, HTTPException, UploadFile, File, Form, Request
from typing import Dict, Any
from datetime import datetime
import json
import cv2
import numpy as np
from fastapi.responses import Response
import base64
from bson import ObjectId

from app.core.database import get_database
from app.core.security import create_access_token, verify_token
from app.models.models import User
from app.services.face_recognition import face_recognition_service

router = APIRouter()

@router.post("/register")
async def register_face(
    name: str = Form(...),
    email: str = Form(...),
    image_data: str = Form(...)
) -> Dict[str, Any]:
    """Register a new user with face recognition"""
    try:
        db = await get_database()

        # Check if user already exists
        existing_user = await db.users.find_one({"email": email})
        if existing_user:
            raise HTTPException(status_code=400, detail="User already exists")

        # Process the uploaded image
        result = face_recognition_service.process_image_for_recognition(image_data)
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])

        # Store the base64 image data directly in MongoDB
        user_doc = {
            "google_id": None,
            "email": email,
            "name": name,
            "picture": None,
            "level": "beginner",  # Default level
            "face_encodings": [{
                "encoding": result["face_encoding"],
                "created_at": datetime.utcnow(),
                "label": "primary"
            }],
            "profile_image_data": image_data,  # Store base64 image data directly
            "auth_method": "face",
            "created_at": datetime.utcnow(),
            "last_login": datetime.utcnow()
        }

        # Insert user
        result = await db.users.insert_one(user_doc)
        user_doc["_id"] = result.inserted_id

        print(f"User created with ID: {result.inserted_id}, email: {email}")  # Debug

        # Create access token
        token = create_access_token({"sub": email, "user_id": str(result.inserted_id)})

        # Create user response without the large image data
        user_response = user_doc.copy()
        user_response.pop('profile_image_data', None)  # Remove image data from response

        return {
            "success": True,
            "user": User(**user_response),
            "token": token,
            "message": "Face registration successful"
        }

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")

@router.post("/login")
async def login_face(image_data: str = Form(...)) -> Dict[str, Any]:
    """Login user with face recognition"""
    try:
        db = await get_database()

        # Process the uploaded image
        result = face_recognition_service.process_image_for_recognition(image_data)
        if "error" in result:
            print(f"Face login image processing error: {result['error']}")  # Debug
            raise HTTPException(status_code=400, detail=result["error"])

        # Get all users with face encodings
        users_with_faces = await db.users.find({
            "face_encodings": {"$exists": True, "$ne": []}
        }).to_list(length=None)

        print(f"Found {len(users_with_faces)} users with face encodings")  # Debug

        if not users_with_faces:
            raise HTTPException(status_code=404, detail="No users registered with face recognition")

        # Try to authenticate
        authenticated_user_id = face_recognition_service.authenticate_user(
            result["face_encoding"],
            [{"user_id": str(user["_id"]), "encoding": enc["encoding"]}
             for user in users_with_faces for enc in user.get("face_encodings", [])]
        )

        if not authenticated_user_id:
            raise HTTPException(status_code=401, detail="Face not recognized")

        # Get the authenticated user
        try:
            user = await db.users.find_one({"_id": ObjectId(authenticated_user_id)})
            print(f"Face login - Found user: {user['email'] if user else 'None'}")  # Debug
        except Exception as e:
            print(f"Error converting user_id to ObjectId: {e}")  # Debug
            raise HTTPException(status_code=404, detail="User not found")

        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Update last login
        await db.users.update_one(
            {"_id": user["_id"]},
            {"$set": {"last_login": datetime.utcnow()}}
        )

        # Create access token
        token = create_access_token({"sub": user["email"], "user_id": str(user["_id"])})

        return {
            "success": True,
            "user": User(**user),
            "token": token,
            "message": "Face login successful"
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Login failed: {str(e)}")

@router.post("/add_face_encoding")
async def add_face_encoding(
    image_data: str = Form(...),
    label: str = Form("additional"),
    request: Request = None
) -> Dict[str, Any]:
    """Add additional face encoding for better recognition (requires authentication)"""
    try:
        # Get authenticated user
        auth_header = request.headers.get("Authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="Authentication required")

        token = auth_header.split(" ")[1]
        payload = verify_token(token)
        if not payload:
            raise HTTPException(status_code=401, detail="Invalid token")

        db = await get_database()
        user = await db.users.find_one({"email": payload["sub"]})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        # Process the uploaded image
        result = face_recognition_service.process_image_for_recognition(image_data)
        if "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])

        # Save the profile image
        image_filename = face_recognition_service.save_face_image(str(user["_id"]), image_data)

        # Add face encoding to existing user
        face_encoding = {
            "encoding": result["face_encoding"],
            "created_at": datetime.utcnow(),
            "label": label
        }

        # Update user document
        await db.users.update_one(
            {"_id": user["_id"]},
            {
                "$push": {"face_encodings": face_encoding},
                "$set": {
                    "profile_image": image_filename,
                    "auth_method": "face",  # Update auth method
                    "updated_at": datetime.utcnow()
                }
            }
        )

        return {
            "success": True,
            "message": "Face encoding added successfully",
            "face_encoding": face_encoding
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to add face encoding: {str(e)}")

@router.get("/check_face_setup")
async def check_face_setup() -> Dict[str, Any]:
    """Check if face recognition is properly set up"""
    try:
        # Test basic functionality
        test_image = np.zeros((100, 100, 3), dtype=np.uint8)
        faces = face_recognition_service.detect_faces(test_image)

        return {
            "success": True,
            "face_detection_working": True,
            "opencv_version": cv2.__version__,
            "message": "Face recognition is properly configured"
        }
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "Face recognition setup has issues"
        }

@router.get("/image/{user_id}")
async def get_face_image(user_id: str) -> Response:
    """Serve face image from MongoDB"""
    try:
        db = await get_database()

        # Find user by ID
        from bson import ObjectId
        user = await db.users.find_one({"_id": ObjectId(user_id)})

        if not user or "profile_image_data" not in user:
            raise HTTPException(status_code=404, detail="Image not found")

        # Decode base64 image data
        image_data = user["profile_image_data"]
        if ',' in image_data:
            image_data = image_data.split(',')[1]

        image_bytes = base64.b64decode(image_data)

        # Return image with appropriate content type
        return Response(content=image_bytes, media_type="image/jpeg")

    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to retrieve image: {str(e)}")