import cv2
import numpy as np
from face_detect import FaceDetector
from embeddings import FaceEmbedding
from db_manager import FaceDatabase

class FaceRecognitionSystem:
    def __init__(self, similarity_threshold=0.6):
        print("Initializing Face Recognition System...")
        self.detector = FaceDetector()
        self.embedder = FaceEmbedding()
        self.db = FaceDatabase()
        self.threshold = similarity_threshold
        print("System ready!\n")
    
    def register_new_user(self, face_img):
        """
        Register a new user with their face
        """
        name = input("No match found. Enter name to register: ").strip()
        
        if not name:
            print("Registration cancelled - no name provided")
            return None
        
        # Generate embedding
        embedding = self.embedder.generate_embedding(face_img)
        
        # Insert into database
        user_id = self.db.insert_user(name, embedding)
        
        print(f"✓ User '{name}' registered successfully!")
        return user_id
    
    def recognize_face(self, face_img):
        """
        Recognize a face or register if unknown
        """
        # Generate embedding
        embedding = self.embedder.generate_embedding(face_img)
        
        # Search in database
        user, similarity = self.db.find_similar_face(embedding, self.threshold)
        
        if user:
            print(f"\n✓ Match found!")
            print(f"  Name: {user['name']}")
            print(f"  Similarity: {similarity:.3f}")
            print(f"  Last seen: {user['last_seen']}")
            return user
        else:
            print(f"\n✗ No match found (best similarity: {similarity:.3f})")
            return self.register_new_user(face_img)
    
    def run_continuous_recognition(self):
        """
        Run continuous face recognition from webcam
        """
        cap = cv2.VideoCapture(0)
        print("\nContinuous Recognition Mode")
        print("Press 'r' to recognize face, 'q' to quit\n")
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            faces = self.detector.detect_faces(frame)
            
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                cv2.putText(frame, "Press 'r' to recognize", (x, y-10),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)
            
            cv2.imshow('Face Recognition System', frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == ord('q'):
                break
            elif key == ord('r') and len(faces) > 0:
                # Recognize the first detected face
                face_img = self.detector.crop_face(frame, faces[0])
                self.recognize_face(face_img)
        
        cap.release()
        cv2.destroyAllWindows()
    
    def run_single_recognition(self):
        """
        Capture and recognize a single face
        """
        print("\nSingle Recognition Mode")
        face_img = self.detector.capture_from_camera()
        
        if face_img is not None:
            self.recognize_face(face_img)
        else:
            print("No face captured")
    
    def list_users(self):
        """
        List all registered users
        """
        users = self.db.get_all_users()
        
        print(f"\n{'='*50}")
        print(f"Registered Users: {len(users)}")
        print(f"{'='*50}")
        
        for i, user in enumerate(users, 1):
            print(f"{i}. {user['name']}")
            print(f"   Created: {user['created_at']}")
            print(f"   Last seen: {user['last_seen']}")
            print()
    
    def close(self):
        """
        Cleanup resources
        """
        self.db.close()
        print("\nSystem closed")

def main():
    system = FaceRecognitionSystem(similarity_threshold=0.6)
    
    while True:
        print("\n" + "="*50)
        print("Face Recognition System")
        print("="*50)
        print("1. Single Recognition (capture once)")
        print("2. Continuous Recognition (live stream)")
        print("3. List all users")
        print("4. Exit")
        print("="*50)
        
        choice = input("Select option: ").strip()
        
        if choice == '1':
            system.run_single_recognition()
        elif choice == '2':
            system.run_continuous_recognition()
        elif choice == '3':
            system.list_users()
        elif choice == '4':
            system.close()
            break
        else:
            print("Invalid option")

if __name__ == "__main__":
    main()