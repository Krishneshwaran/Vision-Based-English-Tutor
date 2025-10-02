import React, {useEffect, useState} from 'react'
import {useParams, useNavigate} from 'react-router-dom'

function StatCard({label, value}){
  return (
    <div className="bg-white p-4 rounded-lg shadow-sm">
      <div className="text-sm text-slate-500">{label}</div>
      <div className="text-2xl font-bold mt-1">{value}</div>
    </div>
  )
}

export default function UserPage(){
  const { id } = useParams()
  const navigate = useNavigate()
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(()=>{
    // Try to fetch user profile from backend API. Fallback to name from URL.
    async function fetchUser(){
      try{
        const res = await fetch(`http://localhost:8000/api/users/${encodeURIComponent(id)}`)
        if(res.ok){
          const data = await res.json()
          setUser(data)
        } else {
          setUser({ name: decodeURIComponent(id), level: 'Beginner', accuracy_score: 0 })
        }
      }catch(e){
        setUser({ name: decodeURIComponent(id), level: 'Beginner', accuracy_score: 0 })
      }finally{
        setLoading(false)
      }
    }
    fetchUser()
  },[id])

  if(loading) return <div className="p-8">Loading...</div>

  return (
    <div className="min-h-screen bg-gray-50 p-8">
      <div className="max-w-4xl mx-auto space-y-6">
      <div className="bg-white p-6 rounded-lg shadow-sm flex items-center gap-6">
        <img src={user?.face_image_path || 'https://via.placeholder.com/96'} alt="avatar" className="w-24 h-24 rounded-full object-cover" />
        <div>
          <h2 className="text-2xl font-semibold">Welcome back, {user?.name}</h2>
          <div className="text-sm text-slate-600">Level: {user?.level}</div>
          <div className="mt-2 flex gap-3">
            <button onClick={()=>navigate('/practice')} className="px-4 py-2 bg-indigo-600 text-white rounded">Continue Learning</button>
            <button onClick={()=>alert('Practice Speaking - not implemented yet')} className="px-4 py-2 border rounded">Practice Speaking</button>
            <button onClick={()=>alert('Start Test - not implemented yet')} className="px-4 py-2 border rounded">Take Test</button>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4">
        <StatCard label="Accuracy" value={`${Math.round(user?.accuracy_score || 0)}%`} />
        <StatCard label="Lessons Completed" value={user?.history?.length || 0} />
        <StatCard label="Current Streak" value={user?.streak || 0} />
      </div>

      <section className="bg-white p-4 rounded-lg shadow-sm">
        <h3 className="font-semibold mb-2">Next lesson</h3>
        <div className="text-sm text-slate-700">{user?.next_lesson || 'Greetings — Basic phrases'}</div>
      </section>

      <section className="bg-white p-4 rounded-lg shadow-sm">
        <h3 className="font-semibold mb-2">Recent activity</h3>
        <ul className="space-y-2 text-sm">
          {(user?.history || []).slice(0,5).map((h, i)=> (
            <li key={i} className="flex justify-between">
              <span>{h.lesson}</span>
              <span className="text-slate-500">{h.score}%</span>
            </li>
          ))}
          {(!user?.history || user.history.length===0) && <li className="text-slate-500">No recent activity</li>}
        </ul>
      </section>

      </div>
    </div>
  )
}