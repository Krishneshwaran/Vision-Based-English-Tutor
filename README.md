<p align="center">
  <img src="https://via.placeholder.com/1000x250?text=AI+Tutor+%7C+Face+Recognition+Powered+English+Learning" alt="AI Tutor Banner"/>
</p>

---

# 🧠 AI Tutor – Face Recognition Powered Learning Platform

AI Tutor is an intelligent learning assistant that uses **real-time face recognition** to provide a **personalized English learning experience** — from **absolute beginner** to **fluent speaker**.

---

## 🎬 Demo

<p align="center">
  <img src="https://via.placeholder.com/800x450.gif?text=Face+Recognition+Demo" alt="Face Recognition GIF Demo"/>
</p>

---

## 🚀 Features

| Feature | Description |
|---------|-------------|
| 👤 Face Registration | Register new users via webcam with multiple snapshots for improved accuracy |
| 🔎 Face Detection & Recognition | One-click face scan that instantly identifies the user |
| 🔐 Auto Login via Face | No usernames or passwords — recognition = login |
| 📚 Adaptive English Teaching | (Phase 4) Dynamic curriculum from beginner → veteran |
| 🧠 Embedding-Based Similarity Search | Face embeddings normalized and compared via cosine similarity |
| ⚡ Modern Frontend | Vite + React for blazing fast UI |

---

## 🏗 Project Structure

```

ai-tutor/
│── backend/
│   ├── main.py              # FastAPI entry point
│   ├── face/
│   │   ├── face_register.py
│   │   ├── face_detect.py
│   │   ├── embeddings.py
│   │   ├── db_manager.py
│── frontend/
│   ├── src/
│   │   ├── App.jsx          # Frontend entry
│   │   ├── pages/
│── README.md

````

---

## ⚙️ Installation & Setup

### 1️⃣ Backend Setup

```bash
cd backend
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate (Windows)
pip install -r requirements.txt
uvicorn main:app --reload
````

### 2️⃣ Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

---

## 📡 API Endpoints

| Method | Endpoint                          | Description                                             |
| ------ | --------------------------------- | ------------------------------------------------------- |
| `GET`  | `/api/facial_scan`                | Opens webcam → Identifies first face → Returns username |
| `POST` | `/api/register_face` *(optional)* | Future expansion for remote registration                |

---

## 🤖 Facial Recognition Flow

1. User clicks **Start Facial Scan** on the frontend
2. Frontend calls **`/api/facial_scan`**
3. FastAPI launches **`face_detect.py`**
4. First detected face is **matched against database**
5. Returns:

   ```json
   { "status": "success", "user": "John Doe" }
   ```
6. Frontend navigates to **Dashboard**

---

## 📈 Roadmap

| Phase   | Feature                        | Status        |
| ------- | ------------------------------ | ------------- |
| Phase 1 | Face Registration              | ✅ Completed   |
| Phase 2 | Face Detection                 | ✅ Completed   |
| Phase 3 | FastAPI + Frontend Integration | ✅ In Progress |
| Phase 4 | English Learning Engine        | 🔄 Next       |
| Phase 5 | Speech + Emotion Tracking      | ⏳ Planned     |

---

## 🧰 Tech Stack

| Layer          | Technology           |
| -------------- | -------------------- |
| Backend        | FastAPI (Python)     |
| Face Detection | OpenCV + MobileNetV2 |
| Database       | MongoDB              |
| Frontend       | Vite + React         |
| Auth           | Face-ID-Based Login  |

---

## 👨‍💻 Author & Credits

Developed by **Your Name / Team Name**

If you’d like to contribute or extend features — feel free to fork & send PRs!

---

```

---

### ✅ What I Need From You to Finalize

- Send **your project banner (1000x250 JPG/PNG)**  
- Send **a short recording (GIF or MP4) of face detection in action**  

→ If you provide them, I’ll **embed them properly** and **finalize the README**!

Want me to **auto-generate a banner for you now**? If yes — give me:

1. **Color theme (Dark / Light / Gradient / Specific colors)**
2. **Logo text (AI Tutor? or something else?)**
3. **Any icons? (📚🤖🧠👩‍🏫 etc.)**

I’ll generate it instantly!
