from pymongo import MongoClient
import numpy as np
from datetime import datetime
import faiss

class FaceDatabase:
    def __init__(self, connection_string="mongodb+srv://krish:krish@study.po9dv.mongodb.net/", db_name="vayadi"):
        self.client = MongoClient(connection_string)
        self.db = self.client[db_name]
        self.users = self.db['users']
        
        # Create index on name for faster queries
        self.users.create_index("name")
        
        # FAISS index for fast similarity search
        self.faiss_index = None
        self.user_ids = []  # Keep track of user IDs corresponding to FAISS index
        self.embedding_dim = 1280  # MobileNetV2 embedding dimension
        
        # Build FAISS index from existing users
        self.rebuild_faiss_index()
        
        print(f"Connected to MongoDB: {db_name}")
    
    def rebuild_faiss_index(self):
        """
        Rebuild FAISS index from all users in database
        """
        users = list(self.users.find())
        
        if len(users) == 0:
            # Initialize empty index
            self.faiss_index = faiss.IndexFlatIP(self.embedding_dim)  # Inner Product (cosine similarity)
            self.user_ids = []
            return
        
        # Create FAISS index
        self.faiss_index = faiss.IndexFlatIP(self.embedding_dim)
        
        embeddings = []
        self.user_ids = []
        
        for user in users:
            embedding = np.array(user['embedding'], dtype='float32')
            embeddings.append(embedding)
            self.user_ids.append(str(user['_id']))
        
        embeddings_matrix = np.vstack(embeddings)
        self.faiss_index.add(embeddings_matrix)
        
        print(f"FAISS index built with {len(users)} users")
    
    def insert_user(self, name, embedding, metadata=None):
        """
        Insert new user with face embedding
        """
        user_doc = {
            'name': name,
            'embedding': embedding.tolist(),
            'created_at': datetime.now(),
            'last_seen': datetime.now()
        }
        
        if metadata:
            user_doc.update(metadata)
        
        result = self.users.insert_one(user_doc)
        
        # Add to FAISS index
        embedding_2d = embedding.reshape(1, -1).astype('float32')
        self.faiss_index.add(embedding_2d)
        self.user_ids.append(str(result.inserted_id))
        
        print(f"User '{name}' inserted with ID: {result.inserted_id}")
        return result.inserted_id
    
    def find_similar_face(self, query_embedding, threshold=0.6):
        """
        Find the most similar face in database
        Returns: (user_doc, similarity_score) or (None, 0)
        """
        if self.faiss_index.ntotal == 0:
            return None, 0
        
        # Search in FAISS index
        query_2d = query_embedding.reshape(1, -1).astype('float32')
        distances, indices = self.faiss_index.search(query_2d, k=1)
        
        similarity = distances[0][0]
        
        if similarity >= threshold:
            from bson import ObjectId
            user_id = self.user_ids[indices[0][0]]
            user = self.users.find_one({'_id': ObjectId(user_id)})
            
            # Update last_seen
            self.users.update_one(
                {'_id': ObjectId(user_id)},
                {'$set': {'last_seen': datetime.now()}}
            )
            
            return user, float(similarity)
        
        return None, float(similarity)
    
    def get_all_users(self):
        """
        Get all users from database
        """
        return list(self.users.find({}, {'embedding': 0}))  # Exclude large embedding field
    
    def delete_user(self, user_id):
        """
        Delete user and rebuild FAISS index
        """
        from bson import ObjectId
        if isinstance(user_id, str):
            user_id = ObjectId(user_id)
            
        result = self.users.delete_one({'_id': user_id})
        if result.deleted_count > 0:
            self.rebuild_faiss_index()
            print(f"User deleted and index rebuilt")
        return result.deleted_count
    
    def close(self):
        """
        Close database connection
        """
        self.client.close()

if __name__ == "__main__":
    # Test database operations
    db = FaceDatabase()
    
    # Create dummy embedding
    dummy_embedding = np.random.rand(1280)
    dummy_embedding = dummy_embedding / np.linalg.norm(dummy_embedding)
    
    # Insert test user
    user_id = db.insert_user("Test User", dummy_embedding)
    
    # Search for similar face
    user, similarity = db.find_similar_face(dummy_embedding)
    if user:
        print(f"Found: {user['name']}, Similarity: {similarity:.3f}")
    
    db.close()