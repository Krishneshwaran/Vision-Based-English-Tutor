import React from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import App from './App'
import UserPage from './pages/User'
import './index.css'

createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/user/guest" replace />} />
        <Route path="/user/:id" element={<App><UserPage/></App>} />
      </Routes>
    </BrowserRouter>
  </React.StrictMode>
)