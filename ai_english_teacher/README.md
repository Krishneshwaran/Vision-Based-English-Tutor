# AI English Teacher

A comprehensive AI-powered English learning application with personalized lessons, progress tracking, face authentication, and voice-based learning.

## Features

- **Face Authentication**: Secure biometric login using face recognition
- **Google OAuth Authentication**: Alternative secure login with Google accounts
- **Personalized Learning**: AI-generated lessons based on user level (Beginner → Intermediate → Advanced)
- **Automatic Level Progression**: Users advance levels automatically upon completion (80% threshold)
- **Unique Lessons**: Each user gets unique activities and content
- **Progress Tracking**: Comprehensive progress monitoring and statistics
- **Text-to-Speech**: ElevenLabs integration for voice-based learning
- **Speech-to-Text**: Voice input capabilities for interactive learning
- **Modern UI**: Clean, responsive React frontend with light blue theme
- **FastAPI Backend**: High-performance Python backend with MongoDB

## Tech Stack

### Backend
- **FastAPI**: Modern Python web framework
- **MongoDB**: NoSQL database for user data and progress
- **ElevenLabs API**: Text-to-speech and speech-to-text
- **Groq API**: AI-powered lesson generation
- **Google OAuth**: Secure authentication
- **Face Recognition**: OpenCV and face-api.js for biometric auth
- **Motor**: Async MongoDB driver

### Frontend
- **React 18**: Modern React with hooks
- **TypeScript**: Type-safe development
- **Vite**: Fast build tool and dev server
- **Tailwind CSS**: Utility-first CSS framework
- **React Router**: Client-side routing
- **Axios**: HTTP client for API calls
- **React Hot Toast**: Toast notifications
- **Face-API.js**: Face recognition in browser

## Prerequisites

- Python 3.8+
- Node.js 16+
- MongoDB (local installation or cloud instance)
- Google OAuth credentials (optional, can use face auth only)
- ElevenLabs API key
- Groq API key

## Quick Start

### 1. Clone and Setup Project Structure

```bash
# The project structure is already set up in the workspace
cd ai_english_teacher
```

### 2. Backend Setup

#### Install Python Dependencies

```bash
cd backend
pip install -r requirements.txt
```

#### Setup MongoDB

**Option A: Local MongoDB**
1. Install MongoDB locally (download from mongodb.com)
2. Start MongoDB service:
   ```bash
   # On Windows
   net start MongoDB

   # On Linux/Mac
   sudo systemctl start mongod
   ```

**Option B: MongoDB Atlas (Cloud)**
1. Create account at mongodb.com/atlas
2. Create a cluster and get connection string
3. Update `MONGODB_URL` in `.env` with your Atlas connection string

#### Configure Environment Variables

Create a `.env` file in the `backend` directory:

```env
# Database
MONGODB_URL=mongodb://localhost:27017
DATABASE_NAME=ai_english_teacher

# Google OAuth (Optional - can use face auth only)
GOOGLE_CLIENT_ID=your_google_client_id
GOOGLE_CLIENT_SECRET=your_google_client_secret
GOOGLE_REDIRECT_URI=http://localhost:8000/auth/google/callback

# JWT
JWT_SECRET_KEY=your-super-secret-jwt-key-change-this-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# ElevenLabs
ELEVEN_API_KEY=your_elevenlabs_api_key
ELEVEN_VOICE_ID=JkpEM0J2p7DL32VXnieS

# Groq API
GROQ_API_KEY=your_groq_api_key
```

**Note**: Replace the placeholder values with your actual API keys.

### 3. Frontend Setup

#### Install Node Dependencies

```bash
cd ../frontend
npm install
```

### 4. Running the Application

#### Start Backend

```bash
cd backend
python main.py
```

The backend will start on `http://localhost:8000`

#### Start Frontend

```bash
cd frontend
npm run dev
```

The frontend will start on `http://localhost:3000`

### 5. Access the Application

1. Open your browser and go to `http://localhost:3000`
2. Choose authentication method:
   - **Face Authentication**: Click camera icon and follow face capture instructions
   - **Google OAuth**: Click "Continue with Google" (if configured)
3. Select your English proficiency level
4. Start learning with personalized AI-generated lessons!

## Learning Flow

1. **Authentication**: Login with face recognition or Google OAuth
2. **Level Selection**: Choose your current English level (Beginner/Intermediate/Advanced)
3. **Lesson Generation**: AI creates personalized lessons based on your level and progress
4. **Interactive Learning**: Complete activities, practice exercises, and get instant feedback
5. **Progress Tracking**: Monitor your improvement and completion statistics
6. **Automatic Advancement**: Complete 80% of level lessons to automatically advance to the next level
7. **Completion**: Finish Advanced level and get redirected to dashboard

## API Endpoints

### Authentication
- `POST /auth/face/register` - Register face for authentication
- `POST /auth/face/login` - Login with face recognition
- `GET /auth/google/login` - Initiate Google OAuth
- `GET /auth/google/callback` - Handle OAuth callback
- `GET /auth/me` - Get current user info
- `POST /auth/set-level` - Set user proficiency level

### Lessons
- `GET /lessons/generate` - Generate new personalized lesson
- `GET /lessons` - Get user's lessons
- `GET /lessons/{lesson_id}` - Get specific lesson
- `POST /lessons/{lesson_id}/complete` - Mark lesson as completed (triggers level progression)
- `POST /lessons/validate-activity` - Validate user activity input

### Progress
- `GET /progress` - Get user progress history
- `GET /progress/stats` - Get progress statistics

## Project Structure

```
ai_english_teacher/
├── backend/
│   ├── main.py                 # FastAPI application entry point
│   ├── requirements.txt        # Python dependencies
│   ├── .env                    # Environment variables (create from .env.example)
│   ├── .env.example            # Environment variables template
│   └── app/
│       ├── core/
│       │   ├── config.py       # Settings and configuration
│       │   ├── database.py     # MongoDB connection
│       │   └── security.py     # JWT and password utilities
│       ├── models/
│       │   └── models.py       # Pydantic data models
│       ├── routers/
│       │   ├── auth.py         # Authentication endpoints
│       │   ├── face_auth.py    # Face recognition endpoints
│       │   ├── lessons.py      # Lesson management & level progression
│       │   └── progress.py     # Progress tracking
│       └── services/
│           ├── auth.py         # Authentication logic
│           ├── ai_lessons.py   # AI lesson generation & validation
│           ├── elevenlabs.py   # TTS/STT services
│           └── face_recognition.py # Face recognition logic
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.ts
│   ├── tailwind.config.js
│   ├── postcss.config.js
│   ├── tsconfig.json
│   ├── tsconfig.node.json
│   └── src/
│       ├── main.tsx
│       ├── App.tsx
│       ├── App.css
│       ├── index.css
│       ├── contexts/
│       │   └── AuthContext.tsx
│       ├── pages/
│       │   ├── Login.tsx
│       │   ├── LevelSelection.tsx
│       │   ├── Dashboard.tsx
│       │   ├── Lesson.tsx
│       │   └── Progress.tsx
│       ├── components/
│       │   └── ProtectedRoute.tsx
│       ├── services/
│       │   ├── api.ts
│       │   └── localFaceStorage.ts
│       └── types/
│           └── index.ts
└── README.md                   # This file
```

## Development Notes

### AI Lesson Generation

The application uses Groq API with the `llama3-8b-8192` model to generate personalized lessons. Each lesson includes:

- Learning objectives and goals
- Vocabulary lists with examples
- Grammar focus and explanations
- Interactive activities and exercises
- Validation logic for different activity types

### Level Progression System

- **Beginner → Intermediate → Advanced**: Structured learning path
- **80% Completion Threshold**: Users must complete 80% of lessons to advance
- **Automatic Advancement**: No manual level changes required
- **Final Level Handling**: Advanced completion redirects to dashboard

### Face Authentication

- **Browser-based**: Uses face-api.js for client-side face detection
- **Secure Storage**: Face embeddings stored securely in IndexedDB
- **Fallback Support**: Google OAuth available as alternative

### Progress Tracking

User progress is stored in MongoDB with the following data:
- Completed lessons and activities
- Performance scores and metrics
- Level progression history
- Learning analytics for AI personalization

## Troubleshooting

### Common Issues

1. **MongoDB Connection Error**
   - Ensure MongoDB is running locally or Atlas connection string is correct
   - Check `MONGODB_URL` in `.env`

2. **API Key Errors**
   - Verify all API keys are correctly set in `.env`
   - Check API key validity and quotas

3. **Face Recognition Issues**
   - Ensure camera permissions are granted in browser
   - Check browser compatibility (Chrome/Firefox recommended)

4. **OAuth Issues**
   - Ensure Google OAuth credentials are correct
   - Verify redirect URI matches Google Console settings

5. **Frontend Build Errors**
   - Run `npm install` in frontend directory
   - Check Node.js version (16+ required)

### Logs

- Backend logs are displayed in the terminal
- Frontend errors appear in browser console
- Check network tab for API request issues

## Environment Variables Reference

| Variable | Description | Required |
|----------|-------------|----------|
| `MONGODB_URL` | MongoDB connection string | Yes |
| `DATABASE_NAME` | MongoDB database name | Yes |
| `GOOGLE_CLIENT_ID` | Google OAuth client ID | No (face auth only) |
| `GOOGLE_CLIENT_SECRET` | Google OAuth client secret | No (face auth only) |
| `JWT_SECRET_KEY` | JWT signing key | Yes |
| `ELEVEN_API_KEY` | ElevenLabs API key | Yes |
| `GROQ_API_KEY` | Groq API key | Yes |

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

This project is for educational purposes. Please ensure compliance with API terms of service for ElevenLabs, Groq, Google OAuth, and MongoDB Atlas.