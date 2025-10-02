# Face Recognition System with MongoDB

A complete face recognition system using OpenCV, TensorFlow, FAISS, and MongoDB with **multi-snapshot registration** for improved accuracy.

## Features

- **Face Detection**: Real-time face detection using Haar Cascades
- **Multi-Snapshot Registration**: Captures 4 face snapshots and averages embeddings for better accuracy
- **Face Embeddings**: Generate 1280-dimensional embeddings using MobileNetV2
- **Fast Search**: FAISS in-memory index for quick similarity search
- **MongoDB Storage**: Persistent storage of user profiles and embeddings
- **Separate Registration & Detection**: Two dedicated apps for registration and recognition

## Architecture

```
REGISTRATION WORKFLOW (face_register.py):
Camera → Capture 4 Snapshots → Generate 4 Embeddings
                                        ↓
                                Average Embeddings
                                        ↓
                                Normalize Vector
                                        ↓
                        Insert to MongoDB + Update FAISS

RECOGNITION WORKFLOW (face_detect.py):
Camera → Detect Face → Crop Face → Generate Embedding
                                            ↓
                                    Search in FAISS Index
                                            ↓
                                    ┌───────┴────────┐
                                    │                │
                              Match Found      No Match
                                    │                │
                            Return Profile    Show "Unknown"
```

## Installation

1. **Install MongoDB**:
   ```bash
   # Ubuntu/Debian
   sudo apt-get install mongodb
   
   # macOS
   brew install mongodb-community
   
   # Start MongoDB
   sudo systemctl start mongodb  # Linux
   brew services start mongodb-community  # macOS
   ```

2. **Install Python dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

### 1. Register New Users:
```bash
python face_register.py
```
- Select "Register new user"
- Enter name
- Press SPACE to start capturing
- System captures 4 snapshots automatically with delay
- Vary your pose slightly between snapshots (turn head, tilt, etc.)
- Embeddings are averaged for better accuracy

### 2. Recognize Faces:
```bash
python face_detect.py
```
- Select "Live Face Recognition"
- Press 'r' to recognize detected face
- System shows match or "Unknown"

### Controls:
**Registration Mode:**
- **SPACE**: Start automatic snapshot capture
- **ESC**: Cancel registration

**Detection Mode:**
- **'r'**: Recognize face in frame
- **'q'**: Quit/Exit

## File Structure

```
face_recognition/
│
├── face_register.py    # User registration with 4 snapshots
├── face_detect.py      # Face recognition/detection
├── embeddings.py       # Face embedding generation
├── db_manager.py       # MongoDB and FAISS operations
├── requirements.txt    # Python dependencies
└── README.md          # This file
```

## How It Works

### 1. Face Registration (`face_register.py`)
- **Multi-Snapshot Capture**: Automatically captures 4 snapshots with delays
- **Pose Variation**: User varies pose between snapshots for robustness
- **Embedding Averaging**: Generates 4 embeddings and averages them
- **Normalization**: Final averaged embedding is normalized
- **Storage**: Stores averaged embedding in MongoDB + FAISS index

### 2. Face Detection (`face_detect.py`)
- Uses Haar Cascade classifier for face detection
- Live webcam feed with real-time face rectangles
- Press 'r' to trigger recognition on detected face
- Shows match result or "Unknown" status

### 3. Embedding Generation (`embeddings.py`)
- Uses MobileNetV2 pretrained on ImageNet
- Generates normalized 1280-dimensional embeddings
- Includes cosine similarity calculation

### 4. Database Management (`db_manager.py`)
- Stores user profiles in MongoDB
- Maintains FAISS index for fast similarity search
- Supports CRUD operations on user data
- Auto-rebuilds FAISS index when needed
- Integrates all components
- Provides interactive menu
- Handles recognition workflow:
  - Capture face → Generate embedding
  - Query FAISS index → Find similar face
  - If match (similarity ≥ 0.6) → Return profile
  - If no match → Prompt for name → Register user

## Configuration

### Similarity Threshold
Adjust in `main.py`:
```python
system = FaceRecognitionSystem(similarity_threshold=0.6)
```
- Lower values (0.4-0.5): More permissive matching
- Higher values (0.7-0.8): Stricter matching

### MongoDB Connection
Modify in `db_manager.py`:
```python
db = FaceDatabase(
    connection_string="mongodb://localhost:27017/",
    db_name="face_recognition"
)
```

### Model Selection
Change embedding model in `embeddings.py` by replacing MobileNetV2 with other models:
- VGG16
- ResNet50
- InceptionV3

## Performance

- **Face Detection**: ~30 FPS on webcam
- **Embedding Generation**: ~50ms per face
- **FAISS Search**: <1ms for 1000 users
- **MongoDB Query**: ~5-10ms

## Troubleshooting

### Camera not working:
```python
# Try different camera index in face_detect.py
cap = cv2.VideoCapture(1)  # Change 0 to 1, 2, etc.
```

### MongoDB connection error:
```bash
# Check if MongoDB is running
sudo systemctl status mongodb  # Linux
brew services list  # macOS
```

### Low recognition accuracy:
- Ensure good lighting conditions
- Adjust similarity threshold
- Recapture face images with better quality
- Train with multiple images per person

## Future Enhancements

- [ ] Multiple faces per user for better accuracy
- [ ] Face anti-spoofing (liveness detection)
- [ ] GPU acceleration for embedding generation
- [ ] REST API for remote access
- [ ] Web interface
- [ ] Face tracking across video frames
- [ ] Age/emotion detection

## License

MIT License

## Credits

- OpenCV for face detection
- TensorFlow/Keras for deep learning
- FAISS for similarity search
- MongoDB for data persistence