import cv2
import numpy as np
from face.embeddings import FaceEmbedding
from face.db_manager import FaceDatabase

class FaceDetector:
    def __init__(self):
        # Load Haar Cascade for face detection
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )
        
    def detect_faces(self, frame):
        """
        Detect faces in a frame
        Returns list of face regions (x, y, w, h)
        """
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )
        return faces
    
    def crop_face(self, frame, face_coords):
        """
        Crop face region from frame
        face_coords: (x, y, w, h)
        """
        x, y, w, h = face_coords
        # Add padding
        padding = 20
        x_pad = max(0, x - padding)
        y_pad = max(0, y - padding)
        w_pad = min(frame.shape[1] - x_pad, w + 2 * padding)
        h_pad = min(frame.shape[0] - y_pad, h + 2 * padding)
        
        cropped = frame[y_pad:y_pad+h_pad, x_pad:x_pad+w_pad]
        return cropped


class FaceRecognitionSystem:
    def __init__(self, similarity_threshold=0.55):
        # print("Initializing Face Recognition System...")
        self.detector = FaceDetector()
        self.embedder = FaceEmbedding()
        self.db = FaceDatabase()
        self.threshold = similarity_threshold
        # print("System ready!\n")
    
    # def recognize_face_live(self):
    #     """
    #     Run live face recognition from webcam
    #     """
    #     cap = cv2.VideoCapture(0)
    #     print("\n" + "="*60)
    #     print("Face Recognition Mode - Press 'r' to recognize, 'q' to quit")
    #     print("="*60 + "\n")
        
    #     recognition_cooldown = 0
    #     last_recognized_name = None
        
    #     while True:
    #         ret, frame = cap.read()
    #         if not ret:
    #             print("Error: Could not read from camera")
    #             break
            
    #         faces = self.detector.detect_faces(frame)
            
    #         # Display instructions
    #         cv2.putText(frame, "Press 'r' to recognize face", (10, 30),
    #                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
    #         cv2.putText(frame, "Press 'q' to quit", (10, 60),
    #                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            
    #         # Draw rectangles and labels
    #         for (x, y, w, h) in faces:
    #             cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                
    #             if last_recognized_name and recognition_cooldown > 0:
    #                 cv2.putText(frame, last_recognized_name, (x, y-10),
    #                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
            
    #         cv2.imshow('Face Recognition System', frame)
            
    #         if recognition_cooldown > 0:
    #             recognition_cooldown -= 1
            
    #         key = cv2.waitKey(1) & 0xFF
            
    #         if key == ord('q'):
    #             break
    #         elif key == ord('r') and len(faces) > 0:
    #             # Recognize the first detected face
    #             face_img = self.detector.crop_face(frame, faces[0])
    #             user = self.recognize_single_face(face_img)
                
    #             if user:
    #                 last_recognized_name = user['name']
    #                 recognition_cooldown = 30  # Show name for 30 frames
    #             else:
    #                 last_recognized_name = "Unknown"
    #                 recognition_cooldown = 30
        
    #     cap.release()
    #     cv2.destroyAllWindows()

    def recognize_face_live(self):
        """
        Run live face recognition from webcam and automatically quit when a match is found
        """
        cap = cv2.VideoCapture(0)
        # print("\n" + "="*60)
        # print("Face Recognition Mode - Automatically detecting faces...")
        # print("System will quit when a match is found")
        # print("="*60 + "\n")
        
        match_found = False
        recognized_name = None
        
        while not match_found:
            ret, frame = cap.read()
            if not ret:
                print("Error: Could not read from camera")
                break
            
            faces = self.detector.detect_faces(frame)
            
            # Display instructions
            cv2.putText(frame, "Automatically detecting faces...", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
            
            # Draw rectangles and labels
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
                
                # Try to recognize each detected face
                face_img = self.detector.crop_face(frame, (x, y, w, h))
                user = self.recognize_single_face(face_img)
                
                if user:
                    recognized_name = user['name']
                    cv2.putText(frame, recognized_name, (x, y-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 255, 0), 2)
                    # print(f"Match found: {recognized_name}")
                    match_found = True
                else:
                    cv2.putText(frame, "Unknown", (x, y-10),
                            cv2.FONT_HERSHEY_SIMPLEX, 0.9, (0, 0, 255), 2)
            
            cv2.imshow('Face Recognition System', frame)
            
            # Check for quit key (optional, in case you want to manually quit)
            if cv2.waitKey(1) & 0xFF == ord('q'):
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        if match_found:
            print(f"User Name: {recognized_name}")
            return recognized_name
        else:
            print("No match found before exiting")

    
    def recognize_single_face(self, face_img):
        """
        Recognize a single face image
        """
        # print("\nAnalyzing face...")
        
        # Generate embedding
        embedding = self.embedder.generate_embedding(face_img)
        
        # Search in database
        user, similarity = self.db.find_similar_face(embedding, self.threshold)
        
        if user:
            # print(f"\n{'='*60}")
            # print(f"✓ MATCH FOUND!")
            # print(f"{'='*60}")
            # print(f"Name:       {user['name']}")
            # print(f"Similarity: {similarity:.3f}")
            # print(f"Registered: {user['created_at']}")
            # print(f"Last seen:  {user['last_seen']}")
            # print(f"{'='*60}\n")
            return user
        else:
            # print(f"\n{'='*60}")
            # print(f"✗ NO MATCH FOUND")
            # print(f"{'='*60}")
            # print(f"Best similarity score: {similarity:.3f}")
            # print(f"Threshold required:    {self.threshold:.3f}")
            # print(f"\nThis face is not registered in the system.")
            # print(f"Please use 'face_register.py' to register new users.")
            # print(f"{'='*60}\n")
            return None
    
    def list_users(self):
        """
        List all registered users
        """
        users = self.db.get_all_users()
        
        print(f"\n{'='*60}")
        print(f"REGISTERED USERS: {len(users)}")
        print(f"{'='*60}")
        
        if len(users) == 0:
            print("No users registered yet.")
            print("Use 'face_register.py' to register new users.")
        else:
            for i, user in enumerate(users, 1):
                print(f"\n{i}. {user['name']}")
                print(f"   ID:          {user['_id']}")
                print(f"   Snapshots:   {user.get('num_snapshots', 'N/A')}")
                print(f"   Created:     {user['created_at']}")
                print(f"   Last seen:   {user['last_seen']}")
        
        print(f"\n{'='*60}\n")
    
    def close(self):
        """
        Cleanup resources
        """
        self.db.close()
        print("\nSystem closed")


def main():
    system = FaceRecognitionSystem(similarity_threshold=0.55)
    
    # print("\n" + "="*60)
    # print(" FACE RECOGNITION SYSTEM - DETECTION MODE")
    # print("="*60)
    # print("Starting Live Face Recognition...")
    # print("Press 'q' to quit when in camera view")
    # print("="*60)
    
    # Directly start live face recognition
    system.recognize_face_live()
    
    system.close()


if __name__ == "__main__":
    main()