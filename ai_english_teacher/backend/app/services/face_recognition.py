import cv2
import numpy as np
import os
from typing import List, Tuple, Optional, Dict, Any
import base64
import io
from PIL import Image
import hashlib
from pathlib import Path

class FaceRecognitionService:
    def __init__(self):
        # Initialize OpenCV's face detector
        self.face_cascade = cv2.CascadeClassifier(
            cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
        )

        # Create images directory if it doesn't exist
        self.images_dir = Path("face_images")
        self.images_dir.mkdir(exist_ok=True)

        # Simple face recognition using feature matching
        # We'll store face encodings as simple feature vectors
        self.known_faces = {}  # user_id -> list of face encodings

    def detect_faces(self, image: np.ndarray) -> List[Tuple[int, int, int, int]]:
        """Detect faces in an image and return bounding boxes"""
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        faces = self.face_cascade.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(30, 30)
        )
        return [(x, y, w, h) for (x, y, w, h) in faces]

    def extract_face_encoding(self, image: np.ndarray, face_box: Tuple[int, int, int, int]) -> Optional[np.ndarray]:
        """Extract face encoding from a detected face"""
        try:
            x, y, w, h = face_box
            face_roi = image[y:y+h, x:x+w]

            if face_roi.size == 0:
                return None

            # Convert to grayscale and resize for consistent encoding
            gray_face = cv2.cvtColor(face_roi, cv2.COLOR_BGR2GRAY)
            resized_face = cv2.resize(gray_face, (100, 100))

            # Extract multiple features for better recognition
            features = []

            # 1. Grayscale histogram (32 bins)
            hist_gray = cv2.calcHist([resized_face], [0], None, [32], [0, 256])
            cv2.normalize(hist_gray, hist_gray, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)
            features.extend(hist_gray.flatten())

            # 2. Simple edge features
            edges = cv2.Canny(resized_face, 100, 200)
            hist_edges = cv2.calcHist([edges], [0], None, [16], [0, 256])
            cv2.normalize(hist_edges, hist_edges, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)
            features.extend(hist_edges.flatten())

            # 3. Additional texture features (simplified)
            # Compute simple texture features
            sobelx = cv2.Sobel(resized_face, cv2.CV_64F, 1, 0, ksize=3)
            sobely = cv2.Sobel(resized_face, cv2.CV_64F, 0, 1, ksize=3)
            texture = cv2.magnitude(sobelx, sobely)
            hist_texture = cv2.calcHist([texture.astype(np.uint8)], [0], None, [16], [0, 256])
            cv2.normalize(hist_texture, hist_texture, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)
            features.extend(hist_texture.flatten())

            return np.array(features, dtype=np.float32)

        except Exception as e:
            print(f"Face encoding extraction error: {e}")
            return None

    def _compute_lbp_features(self, image: np.ndarray, radius: int = 1, n_points: int = 8) -> np.ndarray:
        """Compute Local Binary Pattern features"""
        height, width = image.shape
        lbp_image = np.zeros((height, width), dtype=np.uint8)

        # Simple LBP implementation
        for i in range(radius, height - radius):
            for j in range(radius, width - radius):
                center = image[i, j]
                code = 0
                for k in range(n_points):
                    angle = 2 * np.pi * k / n_points
                    x = int(i + radius * np.cos(angle))
                    y = int(j + radius * np.sin(angle))
                    if x >= 0 and x < height and y >= 0 and y < width:
                        if image[x, y] >= center:
                            code |= (1 << k)
                lbp_image[i, j] = code

        # Compute histogram of LBP values
        hist = cv2.calcHist([lbp_image], [0], None, [256], [0, 256])
        cv2.normalize(hist, hist, alpha=0, beta=1, norm_type=cv2.NORM_MINMAX)

        return hist.flatten()[:50]  # Take first 50 features

    def compare_faces(self, face1: np.ndarray, face2: np.ndarray, threshold: float = 0.8) -> float:
        """Compare two face encodings and return similarity score (0-1)"""
        try:
            len1, len2 = len(face1), len(face2)

            # If encodings have different lengths, try to handle backward compatibility
            if len1 != len2:
                try:
                    # For backward compatibility, try to compare the minimum overlapping features
                    min_len = min(len1, len2)
                    if min_len > 0:
                        # Take the first min_len features from both
                        face1_trunc = face1[:min_len]
                        face2_trunc = face2[:min_len]

                        # Use cosine similarity on truncated vectors
                        norm1 = np.linalg.norm(face1_trunc)
                        norm2 = np.linalg.norm(face2_trunc)

                        if norm1 > 0 and norm2 > 0:
                            cosine_sim = np.dot(face1_trunc, face2_trunc) / (norm1 * norm2)
                            similarity = (cosine_sim + 1) / 2
                            return max(0, min(1, similarity))

                    return 0.0
                except Exception as e:
                    return 0.0

            # Handle 64-feature encodings (multi-feature format)
            if len1 == 64:
                # For multi-feature encodings, use cosine similarity
                # Normalize the vectors
                norm1 = np.linalg.norm(face1)
                norm2 = np.linalg.norm(face2)

                if norm1 == 0 or norm2 == 0:
                    return 0.0

                # Cosine similarity
                cosine_sim = np.dot(face1, face2) / (norm1 * norm2)

                # Convert to correlation-like score (0-1 range)
                similarity = (cosine_sim + 1) / 2

                return max(0, min(1, similarity))

            # Handle other encoding lengths if needed in the future
            else:
                # Default comparison using histogram correlation
                correlation = cv2.compareHist(face1.reshape(-1, 1), face2.reshape(-1, 1), cv2.HISTCMP_CORREL)
                return correlation

        except Exception as e:
            print(f"Face comparison error: {e}")
            return 0.0

    def save_face_image(self, user_id: str, image_data: str, filename: str = None) -> str:
        """Store face image data (now just returns the data since we store in MongoDB)"""
        # Since we're storing images in MongoDB, we just return the image data
        return image_data

    def load_face_image(self, filename: str) -> Optional[np.ndarray]:
        """Load face image from disk"""
        filepath = self.images_dir / filename
        if not filepath.exists():
            return None

        image = cv2.imread(str(filepath))
        return image

    def process_image_for_recognition(self, image_data: str) -> Optional[Dict[str, Any]]:
        """Process uploaded image for face recognition"""
        try:
            # Handle data URL format (remove prefix if present)
            if image_data.startswith('data:image'):
                image_data = image_data.split(',')[1]

            # Decode base64 image
            try:
                image_bytes = base64.b64decode(image_data)
            except Exception as decode_error:
                return {"error": f"Invalid base64 image data: {str(decode_error)}"}

            try:
                image = Image.open(io.BytesIO(image_bytes))
            except Exception as pil_error:
                return {"error": f"Invalid image format: {str(pil_error)}"}

            # Convert to OpenCV format
            try:
                image_cv = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            except Exception as cv_error:
                return {"error": f"Image conversion failed: {str(cv_error)}"}

            # Detect faces
            faces = self.detect_faces(image_cv)

            if not faces:
                return {"error": "No face detected in the image"}

            if len(faces) > 1:
                return {"error": "Multiple faces detected. Please upload an image with only one face"}

            # Extract face encoding
            face_box = faces[0]
            face_encoding = self.extract_face_encoding(image_cv, face_box)

            if face_encoding is None:
                return {"error": "Could not extract face features"}

            return {
                "success": True,
                "face_encoding": face_encoding.tolist(),  # Convert to list for JSON serialization
                "face_box": face_box
            }

        except Exception as e:
            return {"error": f"Image processing failed: {str(e)}"}

    def register_user_face(self, user_id: str, face_encoding: List[float]) -> bool:
        """Register a user's face encoding"""
        try:
            # Convert back to numpy array
            encoding_array = np.array(face_encoding)

            # Store in memory (in production, this should be persisted to database)
            if user_id not in self.known_faces:
                self.known_faces[user_id] = []

            self.known_faces[user_id].append(encoding_array)

            return True
        except Exception as e:
            print(f"Face registration failed: {e}")
            return False

    def authenticate_user(self, face_encoding: List[float], stored_encodings: List[Dict[str, Any]]) -> Optional[str]:
        """Authenticate user by comparing face encoding with stored encodings"""
        try:
            encoding_array = np.array(face_encoding, dtype=np.float32)

            best_match = None
            best_score = 0.0

            # Compare with all stored encodings
            for stored in stored_encodings:
                stored_encoding = np.array(stored['encoding'], dtype=np.float32)
                score = self.compare_faces(encoding_array, stored_encoding)

                if score > best_score:
                    best_score = score
                    best_match = stored['user_id']

            print(f"Face authentication - Best score: {best_score:.3f}, Threshold: 0.6")  # Debug

            # Threshold for recognition (correlation > 0.6 means similar - lowered for better matching)
            if best_score > 0.6:
                return best_match

            return None

        except Exception as e:
            print(f"Face authentication failed: {e}")
            return None

# Global instance
face_recognition_service = FaceRecognitionService()