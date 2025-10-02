# database/users.py

from datetime import datetime
from .db import users_collection
from bson.objectid import ObjectId

# -------------------------------
# USER CREATION / REGISTRATION
# -------------------------------

def create_user(name, face_embedding):
    """
    Insert a new user with basic profile.
    """
    user_data = {
        "name": name,
        "face_embedding": face_embedding,  # List of floats (128 values)
        "level": "Beginner",
        "last_lesson": None,
        "accuracy_score": 0,
        "history": []
    }
    
    result = users_collection.insert_one(user_data)
    return str(result.inserted_id)  # Return MongoDB string ID


# -------------------------------
# USER LOOKUP
# -------------------------------

def get_user_by_id(user_id):
    """
    Retrieve user by MongoDB _id.
    """
    return users_collection.find_one({"_id": ObjectId(user_id)})


def get_all_users():
    """
    Return all users (useful for comparing face encodings).
    """
    return list(users_collection.find())


# -------------------------------
# PROGRESS UPDATE
# -------------------------------

def update_user_progress(user_id, lesson, score):
    """
    Append lesson result to history, update last lesson & avg score.
    """
    users_collection.update_one(
        {"_id": ObjectId(user_id)},
        {
            "$set": {
                "last_lesson": lesson,
                "accuracy_score": score,
            },
            "$push": {
                "history": {
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "lesson": lesson,
                    "score": score
                }
            }
        }
    )


# -------------------------------
# LEVEL MANAGEMENT
# -------------------------------

def update_user_level(user_id, new_level):
    users_collection.update_one(
        {"_id": ObjectId(user_id)},
        {"$set": {"level": new_level}}
    )


# -------------------------------
# DEBUGGING / TEST RUN
# -------------------------------

if __name__ == "__main__":
    print("All Users:")
    for user in get_all_users():
        print(user)
