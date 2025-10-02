import cv2
import numpy as np
from tensorflow.keras.applications.mobilenet_v2 import MobileNetV2, preprocess_input
from tensorflow.keras.models import Model
import tensorflow as tf

class FaceEmbedding:
    def __init__(self):
        # Load MobileNetV2 pretrained on ImageNet
        base_model = MobileNetV2(
            weights='imagenet',
            include_top=False,
            pooling='avg',
            input_shape=(224, 224, 3)
        )
        
        # Use the model for feature extraction
        self.model = Model(
            inputs=base_model.input,
            outputs=base_model.output
        )
        
        print("Embedding model loaded successfully")
    
    def preprocess_face(self, face_img):
        """
        Preprocess face image for the model
        """
        # Resize to model input size
        resized = cv2.resize(face_img, (224, 224))
        
        # Convert BGR to RGB
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB)
        
        # Expand dimensions and preprocess
        img_array = np.expand_dims(rgb, axis=0)
        preprocessed = preprocess_input(img_array)
        
        return preprocessed
    
    def generate_embedding(self, face_img):
        """
        Generate embedding vector for a face image
        Returns: numpy array of shape (1280,)
        """
        preprocessed = self.preprocess_face(face_img)
        embedding = self.model.predict(preprocessed, verbose=0)
        
        # Normalize the embedding
        embedding = embedding / np.linalg.norm(embedding)
        
        return embedding.flatten()
    
    def cosine_similarity(self, emb1, emb2):
        """
        Calculate cosine similarity between two embeddings
        Returns: similarity score (0 to 1)
        """
        return np.dot(emb1, emb2) / (np.linalg.norm(emb1) * np.linalg.norm(emb2))

if __name__ == "__main__":
    # Test the embedding generation
    embedder = FaceEmbedding()
    
    # Load a test image
    img = cv2.imread('test_face.jpg')
    if img is not None:
        embedding = embedder.generate_embedding(img)
        print(f"Embedding shape: {embedding.shape}")
        print(f"Embedding (first 10 values): {embedding[:10]}")