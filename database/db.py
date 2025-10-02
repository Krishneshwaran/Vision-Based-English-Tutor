from pymongo import MongoClient

# Replace with your actual MongoDB Atlas URI
MONGO_URI = "mongodb+srv://krish:krish@study.po9dv.mongodb.net/"

client = MongoClient(MONGO_URI)

db = client["vayadi"]  # database name
users_collection = db["users"]  # collection for user data

def test_connection():
    try:
        client.admin.command("ping")
        print("✅ MongoDB connection successful!")
    except Exception as e:
        print("❌ MongoDB connection failed:", e)

if __name__ == "__main__":
    test_connection()
