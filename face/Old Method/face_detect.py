import cv2
import numpy as np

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
    
    def capture_from_camera(self):
        """
        Capture face from webcam
        Returns cropped face image
        """
        cap = cv2.VideoCapture(0)
        print("Press SPACE to capture face, ESC to exit")
        
        captured_face = None
        
        while True:
            ret, frame = cap.read()
            if not ret:
                break
            
            faces = self.detect_faces(frame)
            
            # Draw rectangles around faces
            for (x, y, w, h) in faces:
                cv2.rectangle(frame, (x, y), (x+w, y+h), (0, 255, 0), 2)
            
            cv2.imshow('Face Detection - Press SPACE to capture', frame)
            
            key = cv2.waitKey(1)
            if key == 27:  # ESC
                break
            elif key == 32 and len(faces) > 0:  # SPACE
                # Capture the first detected face
                captured_face = self.crop_face(frame, faces[0])
                break
        
        cap.release()
        cv2.destroyAllWindows()
        
        return captured_face

if __name__ == "__main__":
    detector = FaceDetector()
    face = detector.capture_from_camera()
    
    if face is not None:
        cv2.imshow('Captured Face', face)
        cv2.waitKey(0)
        cv2.destroyAllWindows()