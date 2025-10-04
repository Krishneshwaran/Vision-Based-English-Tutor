import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { progressAPI } from '../services/api';
import { ArrowLeft, TrendingUp, Target, BookOpen } from 'lucide-react';
import { Progress as ProgressType } from '../types';

const Progress: React.FC = () => {
  const { logout } = useAuth();
  const navigate = useNavigate();
  const [progress, setProgress] = useState<ProgressType[]>([]);
  const [stats, setStats] = useState<any>(null);
  const [isLoading, setIsLoading] = useState(true);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  useEffect(() => {
    loadProgressData();
  }, []);

  const loadProgressData = async () => {
    try {
      const [progressData, statsData] = await Promise.all([
        progressAPI.getProgress(),
        progressAPI.getStats()
      ]);
      setProgress(progressData);
      setStats(statsData);
    } catch (error) {
      console.error('Error loading progress data:', error);
    } finally {
      setIsLoading(false);
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-4">
            <button
              onClick={() => navigate('/roadmap')}
              className="flex items-center text-gray-600 hover:text-gray-900"
            >
              <ArrowLeft className="h-5 w-5 mr-2" />
              Back to Roadmap
            </button>
            <h1 className="text-xl font-semibold text-gray-900">Your Progress</h1>
            <button
              onClick={handleLogout}
              className="btn-secondary bg-red-50 text-red-600 hover:bg-red-100 hover:text-red-700 border-red-200"
            >
              Logout
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Stats Overview */}
        {stats && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
            <div className="card">
              <div className="flex items-center">
                <div className="p-2 bg-primary-100 rounded-lg">
                  <BookOpen className="h-6 w-6 text-primary-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Total Lessons</p>
                  <p className="text-2xl font-semibold text-gray-900">{stats.total_lessons}</p>
                </div>
              </div>
            </div>

            <div className="card">
              <div className="flex items-center">
                <div className="p-2 bg-green-100 rounded-lg">
                  <TrendingUp className="h-6 w-6 text-green-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Completed</p>
                  <p className="text-2xl font-semibold text-gray-900">{stats.completed_lessons}</p>
                </div>
              </div>
            </div>

            <div className="card">
              <div className="flex items-center">
                <div className="p-2 bg-blue-100 rounded-lg">
                  <Target className="h-6 w-6 text-blue-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Completion Rate</p>
                  <p className="text-2xl font-semibold text-gray-900">{stats.completion_rate}%</p>
                </div>
              </div>
            </div>

            <div className="card">
              <div className="flex items-center">
                <div className="p-2 bg-yellow-100 rounded-lg">
                  <TrendingUp className="h-6 w-6 text-yellow-600" />
                </div>
                <div className="ml-4">
                  <p className="text-sm font-medium text-gray-600">Average Score</p>
                  <p className="text-2xl font-semibold text-gray-900">{stats.average_score}%</p>
                </div>
              </div>
            </div>
          </div>
        )}

        {/* Progress History */}
        <div className="card">
          <h2 className="text-xl font-semibold text-gray-900 mb-6">Progress History</h2>

          {progress.length === 0 ? (
            <div className="text-center py-8">
              <BookOpen className="h-12 w-12 text-gray-400 mx-auto mb-4" />
              <p className="text-gray-600">No progress yet. Complete some lessons to see your progress!</p>
            </div>
          ) : (
            <div className="space-y-4">
              {progress.map((item) => (
                <div key={item.id} className="flex items-center justify-between p-4 border border-gray-200 rounded-lg">
                  <div>
                    <h3 className="font-medium text-gray-900">Lesson {item.lesson_id.slice(-8)}</h3>
                    <p className="text-sm text-gray-600">
                      Completed on {new Date(item.completed_at).toLocaleDateString()}
                    </p>
                    <p className="text-sm text-gray-500">
                      Activities completed: {item.activities_completed.length}
                    </p>
                  </div>
                  <div className="text-right">
                    <div className="text-2xl font-semibold text-primary-600">{item.score}%</div>
                    <div className="text-sm text-gray-500">Score</div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
};

export default Progress;