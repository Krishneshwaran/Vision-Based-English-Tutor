// Practice.jsx
import React, { useState, useRef } from "react";
import { useNavigate } from "react-router-dom";

export default function Practice(){
  const navigate = useNavigate();
  const [sessionId, setSessionId] = useState(null);
  const [promptText, setPromptText] = useState("");
  const [ttsUrl, setTtsUrl] = useState(null);
  const [transcript, setTranscript] = useState("");
  const [score, setScore] = useState(null);
  const [recording, setRecording] = useState(false);
  const mediaRecorderRef = useRef(null);
  const chunksRef = useRef([]);

  async function startSession(user = "guest"){
    const res = await fetch("http://localhost:8000/api/session/start", {
      method: "POST",
      headers: {"Content-Type":"application/json"},
      body: JSON.stringify({ user, module: "vocabulary" })
    });
    const data = await res.json();
    setSessionId(data.session_id);
    await fetchNext(data.session_id);
  }

  async function fetchNext(sid){
    const res = await fetch(`http://localhost:8000/api/session/${sid}/next`);
    const data = await res.json();
    if(data.done){
      setPromptText("Session complete!");
      setTtsUrl(null);
    } else {
      setPromptText(data.prompt_text);
      // backend returns web path e.g. /static/tts/<sid>/<file>.mp3
      setTtsUrl(data.tts_url);
      setTranscript("");
      setScore(null);
    }
  }

  function playTts(){
    if(!ttsUrl) return;
    try {
      // Construct full URL for audio file
      const audioUrl = ttsUrl.startsWith('http') ? ttsUrl : `http://localhost:8000${ttsUrl}`;
      const audio = new Audio(audioUrl);
      
      audio.onerror = (error) => {
        console.error('Audio playback error:', error);
        console.error('Failed to load audio from:', audioUrl);
      };
      
      audio.onloadstart = () => {
        console.log('Loading audio from:', audioUrl);
      };
      
      audio.play().catch(error => {
        console.error('Error playing audio:', error);
      });
    } catch (error) {
      console.error('Error in playTts:', error);
    }
  }

  async function startRecording(){
    setTranscript(""); setScore(null);
    const stream = await navigator.mediaDevices.getUserMedia({ audio:true });
    const mediaRecorder = new MediaRecorder(stream);
    chunksRef.current = [];
    mediaRecorder.ondataavailable = (e) => {
      if(e.data.size>0) chunksRef.current.push(e.data);
    };
    mediaRecorder.onstop = async () => {
      const blob = new Blob(chunksRef.current, { type: "audio/webm" });
      const form = new FormData();
      form.append("file", blob, "rec.webm");
      const res = await fetch(`http://localhost:8000/api/session/${sessionId}/submit`, { method: "POST", body: form });
      const data = await res.json();
      setTranscript(data.transcript);
      setScore(data.score);
      // auto fetch next prompt
      await fetchNext(sessionId);
    };
    mediaRecorder.start();
    mediaRecorderRef.current = mediaRecorder;
    setRecording(true);
  }

  function stopRecording(){
    if(mediaRecorderRef.current){
      mediaRecorderRef.current.stop();
      setRecording(false);
    }
  }

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-4xl mx-auto">
        {/* Header with navigation */}
        <div className="mb-6 flex items-center justify-between">
          <h1 className="text-3xl font-bold">Practice Session</h1>
          <button 
            onClick={() => navigate(-1)} 
            className="px-4 py-2 bg-gray-200 text-gray-700 rounded hover:bg-gray-300"
          >
            ← Back
          </button>
        </div>

        {!sessionId ? (
          <div className="bg-white p-6 rounded-lg shadow-sm">
            <h2 className="text-xl font-semibold mb-4">Start Practice</h2>
            <button onClick={() => startSession("guest")} className="px-4 py-2 bg-indigo-600 text-white rounded hover:bg-indigo-700">Start Session</button>
          </div>
      ) : (
        <div className="bg-white p-6 rounded-lg shadow-sm">
          <h3 className="text-lg font-semibold mb-4">Practice Prompt:</h3>
          <div className="p-4 bg-gray-50 rounded-lg mb-4 text-lg">{promptText}</div>
          <div className="flex gap-3 mb-6">
            <button 
              onClick={playTts} 
              className="px-4 py-2 bg-blue-600 text-white rounded hover:bg-blue-700 disabled:bg-gray-300" 
              disabled={!ttsUrl}
            >
              🔊 Play Example
            </button>
            {!recording ? (
              <button 
                onClick={startRecording} 
                className="px-4 py-2 bg-red-600 text-white rounded hover:bg-red-700"
              >
                🎤 Start Recording
              </button>
            ) : (
              <button 
                onClick={stopRecording} 
                className="px-4 py-2 bg-gray-600 text-white rounded hover:bg-gray-700"
              >
                ⏹ Stop Recording
              </button>
            )}
          </div>

          <div className="border-t pt-4">
            <div className="mb-2"><strong>Your Speech (Transcript):</strong></div>
            <div className="p-3 bg-gray-50 rounded-lg mb-3 min-h-[40px]">{transcript || "Your speech will appear here..."}</div>
            <div className="flex items-center gap-2">
              <strong>Score:</strong> 
              <span className={`px-2 py-1 rounded ${score !== null ? (score >= 80 ? 'bg-green-100 text-green-800' : score >= 60 ? 'bg-yellow-100 text-yellow-800' : 'bg-red-100 text-red-800') : 'bg-gray-100 text-gray-600'}`}>
                {score !== null ? `${score}%` : "Not scored yet"}
              </span>
            </div>
          </div>
        </div>
      )}
      </div>
    </div>
  )
}
