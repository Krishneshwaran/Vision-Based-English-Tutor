# recognize_face.py
import cv2
import face_recognition
import pymongo
from pymongo import MongoClient
import numpy as np
from datetime import datetime

class FaceRecognition:
    def __init__(self, mongo_uri="mongodb+srv://krish:krish@study.po9dv.mongodb.net/", db_name="vayadi"):
        """Initialize MongoDB connection and load face encodings"""
        try:
            self.client = MongoClient(mongo_uri)
            self.db = self.client[db_name]
            self.students_collection = self.db['students']
            self.face_encodings_collection = self.db['face_encodings']
            self.attendance_collection = self.db['attendance_logs']
            
            print("✓ Connected to MongoDB successfully")
            
            # Load all face encodings into memory
            self.known_encodings = []
            self.known_student_ids = []
            self.known_names = []
            self.load_face_encodings()
            
        except Exception as e:
            print(f"✗ MongoDB connection error: {e}")
            exit(1)
    
    def load_face_encodings(self):
        """Load all face encodings from MongoDB"""
        print("\n⏳ Loading face encodings from database...")
        
        try:
            # Get all face encodings with student info
            pipeline = [
                {
                    "$lookup": {
                        "from": "students",
                        "localField": "student_id",
                        "foreignField": "student_id",
                        "as": "student_info"
                    }
                },
                {
                    "$unwind": "$student_info"
                },
                {
                    "$match": {
                        "student_info.status": "active"
                    }
                }
            ]
            
            results = self.face_encodings_collection.aggregate(pipeline)
            
            for doc in results:
                # Convert list back to numpy array
                encoding = np.array(doc['face_encoding'])
                self.known_encodings.append(encoding)
                self.known_student_ids.append(doc['student_id'])
                self.known_names.append(doc['student_info']['name'])
            
            print(f"✓ Loaded {len(self.known_names)} face encodings")
            
            if len(self.known_names) == 0:
                print("⚠ Warning: No registered faces found in database")
                print("Please register faces first using register_face.py")
            
        except Exception as e:
            print(f"✗ Error loading face encodings: {e}")
    
    def get_student_info(self, student_id):
        """Retrieve complete student information"""
        student = self.students_collection.find_one({"student_id": student_id})
        
        if student:
            return {
                "student_id": student['student_id'],
                "name": student['name'],
                "email": student['email'],
                "course": student['course'],
                "phone": student.get('phone', 'N/A'),
                "enrollment_date": student['enrollment_date']
            }
        return None
    
    def log_attendance(self, student_id, confidence_score):
        """Log attendance with timestamp"""
        try:
            attendance_doc = {
                "student_id": student_id,
                "login_time": datetime.now(),
                "confidence_score": float(confidence_score),
                "date": datetime.now().strftime("%Y-%m-%d"),
                "time": datetime.now().strftime("%H:%M:%S")
            }
            
            self.attendance_collection.insert_one(attendance_doc)
            return True
        except Exception as e:
            print(f"✗ Error logging attendance: {e}")
            return False
    
    def recognize_face_from_camera(self, tolerance=0.6):
        """Recognize faces in real-time from camera"""
        if len(self.known_encodings) == 0:
            print("✗ No faces registered in database!")
            return None
        
        cap = cv2.VideoCapture(0)
        print("\n📷 Camera started - Position your face")
        print("Press 'Space' to check face | 'Q' to quit")
        
        recognized_student = None
        last_log_time = {}
        
        while True:
            ret, frame = cap.read()
            if not ret:
                print("✗ Failed to access camera")
                break
            
            # Resize for faster processing
            small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
            rgb_small = cv2.cvtColor(small_frame, cv2.COLOR_BGR2RGB)
            
            # Detect faces
            face_locations = face_recognition.face_locations(rgb_small)
            face_encodings = face_recognition.face_encodings(rgb_small, face_locations)
            
            # Scale back up face locations
            face_locations = [(top*4, right*4, bottom*4, left*4) 
                             for (top, right, bottom, left) in face_locations]
            
            # Process each detected face
            for (top, right, bottom, left), face_encoding in zip(face_locations, face_encodings):
                # Compare with known faces
                matches = face_recognition.compare_faces(self.known_encodings, face_encoding, tolerance=tolerance)
                face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
                
                name = "Unknown"
                confidence = 0
                student_id = None
                color = (0, 0, 255)  # Red for unknown
                
                if True in matches:
                    best_match_idx = np.argmin(face_distances)
                    if matches[best_match_idx]:
                        student_id = self.known_student_ids[best_match_idx]
                        name = self.known_names[best_match_idx]
                        confidence = 1 - face_distances[best_match_idx]
                        color = (0, 255, 0)  # Green for recognized
                        
                        # Log attendance (prevent duplicates within 60 seconds)
                        current_time = datetime.now()
                        if student_id not in last_log_time or \
                           (current_time - last_log_time[student_id]).seconds > 60:
                            self.log_attendance(student_id, confidence)
                            last_log_time[student_id] = current_time
                            recognized_student = self.get_student_info(student_id)
                
                # Draw rectangle around face
                cv2.rectangle(frame, (left, top), (right, bottom), color, 2)
                
                # Draw label background
                cv2.rectangle(frame, (left, bottom - 70), (right, bottom), color, cv2.FILLED)
                
                # Display name and confidence
                cv2.putText(frame, name, (left + 6, bottom - 45),
                           cv2.FONT_HERSHEY_DUPLEX, 0.6, (255, 255, 255), 1)
                
                if student_id:
                    cv2.putText(frame, f"ID: {student_id}", (left + 6, bottom - 25),
                               cv2.FONT_HERSHEY_DUPLEX, 0.5, (255, 255, 255), 1)
                    cv2.putText(frame, f"Match: {confidence:.1%}", (left + 6, bottom - 5),
                               cv2.FONT_HERSHEY_DUPLEX, 0.5, (255, 255, 255), 1)
            
            # Display instructions
            cv2.putText(frame, "Press 'Q' to Quit", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            cv2.imshow('Face Recognition', frame)
            
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        return recognized_student
    
    def recognize_single_face(self, tolerance=0.6):
        """Capture and recognize a single face, return student name"""
        if len(self.known_encodings) == 0:
            print("✗ No faces registered in database!")
            return None
        
        cap = cv2.VideoCapture(0)
        print("\n📷 Position your face in the frame")
        print("Press 'Space' to check | 'Q' to quit")
        
        result = None
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            
            # Draw rectangles
            for (top, right, bottom, left) in face_locations:
                cv2.rectangle(frame, (left, top), (right, bottom), (0, 255, 0), 2)
            
            cv2.putText(frame, "Press SPACE to recognize | Q to quit", (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)
            cv2.imshow('Face Recognition', frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord(' '):  # Space bar
                if len(face_locations) == 1:
                    face_encodings = face_recognition.face_encodings(rgb_frame, face_locations)
                    
                    if face_encodings:
                        face_encoding = face_encodings[0]
                        
                        # Compare with known faces
                        face_distances = face_recognition.face_distance(self.known_encodings, face_encoding)
                        best_match_idx = np.argmin(face_distances)
                        
                        if face_distances[best_match_idx] < tolerance:
                            student_id = self.known_student_ids[best_match_idx]
                            result = self.get_student_info(student_id)
                            confidence = 1 - face_distances[best_match_idx]
                            result['confidence'] = confidence
                            
                            # Log attendance
                            self.log_attendance(student_id, confidence)
                            
                            print("\n" + "="*60)
                            print("✓ FACE RECOGNIZED!")
                            print("="*60)
                            print(f"Name: {result['name']}")
                            print(f"Student ID: {result['student_id']}")
                            print(f"Course: {result['course']}")
                            print(f"Email: {result['email']}")
                            print(f"Confidence: {confidence:.1%}")
                            print("="*60)
                            break
                        else:
                            print("✗ Face not recognized in database")
                
                elif len(face_locations) == 0:
                    print("✗ No face detected")
                else:
                    print("✗ Multiple faces detected. Please ensure only one person.")
            
            elif key == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        return result
    
    def close(self):
        """Close MongoDB connection"""
        self.client.close()


def main():
    """Main recognition interface - Direct to continuous recognition mode"""
    recognition = FaceRecognition()
    
    print("\n" + "="*60)
    print("FACE RECOGNITION SYSTEM")
    print("="*60)
    print("Starting continuous recognition mode...")
    print("Press 'q' to quit when in camera view")
    print("="*60)
    
    # Directly start continuous recognition mode
    recognition.recognize_face_from_camera()
    
    recognition.close()
    print("\nGoodbye!")


if __name__ == "__main__":
    main()