import cv2
import numpy as np
import time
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


class FaceRegistrationSystem:
    def __init__(self, num_snapshots=4):
        print("Initializing Face Registration System...")
        self.detector = FaceDetector()
        self.embedder = FaceEmbedding()
        self.db = FaceDatabase()
        self.num_snapshots = num_snapshots
        print("System ready!\n")
    
    def capture_multiple_snapshots(self):
        """
        Capture multiple face snapshots for better accuracy
        Returns list of face images
        """
        cap = cv2.VideoCapture(0)
        snapshots = []
        snapshot_count = 0
        countdown = 0
        capturing = False
        
        print(f"\n{'='*60}")
        print(f"SNAPSHOT CAPTURE MODE - {self.num_snapshots} snapshots needed")
        print(f"{'='*60}")
        print("Position your face in the frame")
        print("Press SPACE to start automatic capture")
        print("Press ESC to cancel\n")
        
        while snapshot_count < self.num_snapshots:
            ret, frame = cap.read()
            if not ret:
                print("Error: Could not read from camera")
                break
            
            faces = self.detector.detect_faces(frame)
            
            # Draw face rectangles
            for (x, y, w, h) in faces:
                color = (0, 255, 0) if capturing else (255, 255, 0)
                cv2.rectangle(frame, (x, y), (x+w, y+h), color, 2)
            
            # Display instructions and status
            status_text = f"Snapshots: {snapshot_count}/{self.num_snapshots}"
            cv2.putText(frame, status_text, (10, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)
            
            if not capturing:
                cv2.putText(frame, "Press SPACE to start", (10, 70),
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            else:
                if countdown > 0:
                    cv2.putText(frame, f"Capturing in {countdown}...", (10, 70),
                               cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
                    countdown -= 1
                else:
                    # Capture snapshot
                    if len(faces) > 0:
                        face_img = self.detector.crop_face(frame, faces[0])
                        snapshots.append(face_img)
                        snapshot_count += 1
                        print(f"✓ Snapshot {snapshot_count}/{self.num_snapshots} captured")
                        
                        if snapshot_count < self.num_snapshots:
                            cv2.putText(frame, "Captured! Next pose...", (10, 110),
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                            countdown = 15  # 15 frames delay (~0.5 seconds)
                        else:
                            cv2.putText(frame, "All snapshots captured!", (10, 110),
                                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)
                    else:
                        print("⚠ No face detected, retrying...")
                        countdown = 10
            
            cv2.imshow('Face Registration - Snapshot Capture', frame)
            
            key = cv2.waitKey(1) & 0xFF
            
            if key == 27:  # ESC
                print("\n✗ Registration cancelled")
                cap.release()
                cv2.destroyAllWindows()
                return None
            elif key == 32 and not capturing and len(faces) > 0:  # SPACE
                capturing = True
                countdown = 10  # Start countdown
        
        # Hold final frame for 1 second
        time.sleep(1)
        cap.release()
        cv2.destroyAllWindows()
        
        return snapshots
    
    def generate_averaged_embedding(self, snapshots):
        """
        Generate embeddings for all snapshots and average them
        Returns averaged embedding vector
        """
        print("\nGenerating embeddings from snapshots...")
        embeddings = []
        
        for i, snapshot in enumerate(snapshots, 1):
            embedding = self.embedder.generate_embedding(snapshot)
            embeddings.append(embedding)
            print(f"  ✓ Embedding {i}/{len(snapshots)} generated")
        
        # Average all embeddings
        averaged_embedding = np.mean(embeddings, axis=0)
        
        # Re-normalize the averaged embedding
        averaged_embedding = averaged_embedding / np.linalg.norm(averaged_embedding)
        
        print(f"✓ Averaged embedding created from {len(snapshots)} snapshots\n")
        return averaged_embedding
    
    def register_new_user(self):
        """
        Complete user registration workflow
        """
        print("\n" + "="*60)
        print(" NEW USER REGISTRATION")
        print("="*60)
        
        # Get user name
        name = input("\nEnter name to register: ").strip()
        
        if not name:
            print("✗ Registration cancelled - no name provided")
            return None
        
        # Check if name already exists
        existing_user = self.db.users.find_one({'name': name})
        if existing_user:
            print(f"\n⚠ Warning: User '{name}' already exists in database")
            choice = input("Do you want to overwrite? (yes/no): ").strip().lower()
            if choice != 'yes':
                print("✗ Registration cancelled")
                return None
            else:
                # Delete existing user
                self.db.delete_user(existing_user['_id'])
                print(f"✓ Existing user '{name}' deleted")
        
        print(f"\nRegistering user: {name}")
        print(f"Please prepare to capture {self.num_snapshots} snapshots")
        print("Tip: Vary your pose slightly for each snapshot (turn head, tilt, etc.)")
        input("\nPress ENTER when ready...")
        
        # Capture snapshots
        snapshots = self.capture_multiple_snapshots()
        
        if snapshots is None or len(snapshots) < self.num_snapshots:
            print("✗ Registration failed - insufficient snapshots")
            return None
        
        # Generate averaged embedding
        averaged_embedding = self.generate_averaged_embedding(snapshots)
        
        # Insert into database with metadata
        metadata = {
            'num_snapshots': len(snapshots),
            'registration_method': 'multi_snapshot_averaged'
        }
        
        user_id = self.db.insert_user(name, averaged_embedding, metadata)
        
        print(f"\n{'='*60}")
        print(f"✓ REGISTRATION SUCCESSFUL!")
        print(f"{'='*60}")
        print(f"User ID:   {user_id}")
        print(f"Name:      {name}")
        print(f"Snapshots: {len(snapshots)}")
        print(f"{'='*60}\n")
        
        return user_id
    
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
        else:
            for i, user in enumerate(users, 1):
                print(f"\n{i}. {user['name']}")
                print(f"   ID:          {user['_id']}")
                print(f"   Snapshots:   {user.get('num_snapshots', 'N/A')}")
                print(f"   Created:     {user['created_at']}")
                print(f"   Last seen:   {user['last_seen']}")
        
        print(f"\n{'='*60}\n")
    
    def delete_user_interactive(self):
        """
        Delete a user interactively
        """
        self.list_users()
        
        name = input("\nEnter name of user to delete (or 'cancel'): ").strip()
        
        if name.lower() == 'cancel':
            print("✗ Delete cancelled")
            return
        
        user = self.db.users.find_one({'name': name})
        
        if not user:
            print(f"✗ User '{name}' not found")
            return
        
        confirm = input(f"Are you sure you want to delete '{name}'? (yes/no): ").strip().lower()
        
        if confirm == 'yes':
            self.db.delete_user(user['_id'])
            print(f"✓ User '{name}' deleted successfully")
        else:
            print("✗ Delete cancelled")
    
    def close(self):
        """
        Cleanup resources
        """
        self.db.close()
        print("\nSystem closed")


def main():
    system = FaceRegistrationSystem(num_snapshots=4)
    
    print("\n" + "="*60)
    print(" FACE REGISTRATION SYSTEM")
    print("="*60)
    print("Starting user registration...")
    print("="*60)
    
    while True:
        # Directly start user registration
        result = system.register_new_user()
        
        if result is not None:
            # Ask if they want to register another user
            another = input("\nRegister another user? (y/n): ").strip().lower()
            if another != 'y':
                break
        else:
            # If registration failed, ask if they want to try again
            retry = input("\nRegistration failed. Try again? (y/n): ").strip().lower()
            if retry != 'y':
                break
    
    system.close()


if __name__ == "__main__":
    main()