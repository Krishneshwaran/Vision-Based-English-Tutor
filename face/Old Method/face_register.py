# register_face.py
import cv2
import face_recognition
import pymongo
from pymongo import MongoClient
import numpy as np
from datetime import datetime
import os

class FaceRegistration:
    def __init__(self, mongo_uri="mongodb+srv://krish:krish@study.po9dv.mongodb.net/", db_name="vayadi"):
        """Initialize MongoDB connection"""
        try:
            self.client = MongoClient(mongo_uri)
            self.db = self.client[db_name]
            self.students_collection = self.db['students']
            self.face_encodings_collection = self.db['face_encodings']
            
            # Create indexes for better performance
            self.students_collection.create_index("email", unique=True)
            self.students_collection.create_index("student_id", unique=True)
            self.face_encodings_collection.create_index("student_id")
            
            print("✓ Connected to MongoDB successfully")
        except Exception as e:
            print(f"✗ MongoDB connection error: {e}")
            exit(1)
    
    def get_next_student_id(self):
        """Generate next student ID"""
        last_student = self.students_collection.find_one(
            sort=[("student_id", pymongo.DESCENDING)]
        )
        return (last_student['student_id'] + 1) if last_student else 1001
    
    def check_email_exists(self, email):
        """Check if email already exists"""
        return self.students_collection.find_one({"email": email}) is not None
    
    def capture_face(self):
        """Capture face from webcam"""
        cap = cv2.VideoCapture(0)
        print("\n📷 Position your face in the frame")
        print("Press 'c' to capture, 'q' to cancel")
        
        face_encoding = None
        captured_frame = None
        
        while True:
            ret, frame = cap.read()
            if not ret:
                print("✗ Failed to access camera")
                break
            
            # Convert to RGB for face_recognition
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            
            # Draw rectangles around detected faces
            display_frame = frame.copy()
            for (top, right, bottom, left) in face_locations:
                cv2.rectangle(display_frame, (left, top), (right, bottom), (0, 255, 0), 2)
                cv2.putText(display_frame, "Face Detected", (left, top - 10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            # Display instructions
            cv2.putText(display_frame, "Press 'C' to Capture | 'Q' to Cancel", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            cv2.imshow('Face Registration', display_frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('c'):
                if len(face_locations) == 1:
                    # Extract face encoding
                    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
                    if face_encodings:
                        face_encoding = face_encodings[0]
                        captured_frame = frame
                        print("✓ Face captured successfully!")
                        break
                elif len(face_locations) == 0:
                    print("✗ No face detected. Please position your face in frame.")
                else:
                    print("✗ Multiple faces detected. Please ensure only one person is in frame.")
            
            elif key == ord('q'):
                print("Registration cancelled")
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        return face_encoding, captured_frame
    
    def save_photo(self, frame, student_id):
        """Save student photo"""
        photo_dir = "student_photos"
        os.makedirs(photo_dir, exist_ok=True)
        
        photo_filename = f"student_{student_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
        photo_path = os.path.join(photo_dir, photo_filename)
        
        cv2.imwrite(photo_path, frame)
        return photo_path
    
    def register_student(self):
        """Complete registration process"""
        print("\n" + "="*60)
        print("STUDENT REGISTRATION - FACE ENROLLMENT")
        print("="*60)
        
        # Capture face first
        face_encoding, captured_frame = self.capture_face()
        
        if face_encoding is None:
            print("✗ Registration failed - No face captured")
            return False
        
        # Get student details
        print("\n--- Enter Student Details ---")
        name = input("Full Name: ").strip()
        email = input("Email: ").strip().lower()
        course = input("Course: ").strip()
        phone = input("Phone (optional): ").strip()
        
        # Validate inputs
        if not name or not email or not course:
            print("✗ Name, email, and course are required!")
            return False
        
        # Check if email exists
        if self.check_email_exists(email):
            print(f"✗ Email '{email}' already registered!")
            return False
        
        # Generate student ID
        student_id = self.get_next_student_id()
        
        # Save photo
        photo_path = self.save_photo(captured_frame, student_id)
        
        # Prepare student document
        student_doc = {
            "student_id": student_id,
            "name": name,
            "email": email,
            "course": course,
            "phone": phone if phone else None,
            "enrollment_date": datetime.now().strftime("%Y-%m-%d"),
            "created_at": datetime.now(),
            "photo_path": photo_path,
            "status": "active"
        }
        
        # Prepare face encoding document
        face_doc = {
            "student_id": student_id,
            "face_encoding": face_encoding.tolist(),  # Convert numpy array to list
            "created_at": datetime.now(),
            "photo_path": photo_path
        }
        
        try:
            # Insert into MongoDB
            self.students_collection.insert_one(student_doc)
            self.face_encodings_collection.insert_one(face_doc)
            
            print("\n" + "="*60)
            print("✓ REGISTRATION SUCCESSFUL!")
            print("="*60)
            print(f"Student ID: {student_id}")
            print(f"Name: {name}")
            print(f"Email: {email}")
            print(f"Course: {course}")
            print(f"Photo saved: {photo_path}")
            print("="*60)
            
            return True
            
        except Exception as e:
            print(f"✗ Database error: {e}")
            return False
    
    def close(self):
        """Close MongoDB connection"""
        self.client.close()


def main():
    """Main registration interface - Direct to student registration"""
    registration = FaceRegistration()
    
    while True:
        # Directly start student registration
        success = registration.register_student()
        
        if success:
            # Ask if they want to register another
            another = input("\nRegister another student? (y/n): ").strip().lower()
            if another != 'y':
                break
        else:
            # If registration failed, ask if they want to try again
            retry = input("\nRegistration failed. Try again? (y/n): ").strip().lower()
            if retry != 'y':
                break
    
    registration.close()
    print("\nGoodbye!")


if __name__ == "__main__":
    main()