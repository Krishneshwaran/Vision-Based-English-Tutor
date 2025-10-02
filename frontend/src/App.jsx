// src/App.jsx
import { useState } from "react";
import { useNavigate } from "react-router-dom";

export default function App() {
  const [loading, setLoading] = useState(false);
  const navigate = useNavigate();

  const startScan = async () => {
    setLoading(true);
    try {
      const res = await fetch("http://localhost:8000/api/facial_scan");
      const data = await res.json();
      
      if (data.status === "success" && data.user) {
        // Navigate to User page with the recognized username
        navigate(`/user/${encodeURIComponent(data.user)}`);
      } else {
        alert("Facial recognition failed. Please try again.");
      }
    } catch (error) {
      console.error("Error during facial scan:", error);
      alert("An error occurred during facial scan. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ textAlign: "center", marginTop: "50px" }}>
      <h1>Welcome to AI Tutor</h1>
      <button onClick={startScan} disabled={loading}>
        {loading ? "Scanning..." : "Start Facial Scan"}
      </button>
    </div>
  );
}
