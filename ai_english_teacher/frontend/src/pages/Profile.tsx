import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { authAPI } from '../services/api';
import toast from 'react-hot-toast';
import { UserProfile, LevelStats, LessonDetail } from '../types';
import { User, BookOpen, Target, TrendingUp, Calendar, CheckCircle, XCircle, BarChart3 } from 'lucide-react';

const Profile: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [profile, setProfile] = useState<UserProfile | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedLevel, setSelectedLevel] = useState<string | null>(null);

  useEffect(() => {
    loadProfileData();
  }, []);

  const loadProfileData = async () => {
    try {
      const profileData = await authAPI.getUserProfile();
      setProfile(profileData);
    } catch (error) {
      console.error('Error loading profile data:', error);
      toast.error('Failed to load profile data');
    } finally {
      setIsLoading(false);
    }
  };

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  const getLevelColor = (level: string) => {
    switch (level) {
      case 'beginner': return 'bg-green-100 text-green-800';
      case 'intermediate': return 'bg-yellow-100 text-yellow-800';
      case 'advanced': return 'bg-red-100 text-red-800';
      default: return 'bg-gray-100 text-gray-800';
    }
  };

  const getProgressColor = (percentage: number) => {
    if (percentage >= 80) return 'bg-green-500';
    if (percentage >= 60) return 'bg-yellow-500';
    if (percentage >= 40) return 'bg-orange-500';
    return 'bg-red-500';
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  if (!profile) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <p className="text-gray-600 mb-4">Failed to load profile data</p>
          <button
            onClick={loadProfileData}
            className="bg-primary-600 text-white px-4 py-2 rounded-lg hover:bg-primary-700"
          >
            Retry
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Header */}
      <div className="bg-white shadow-sm border-b">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center py-6">
            <div className="flex items-center space-x-4">
              <User className="h-8 w-8 text-primary-600" />
              <div>
                <h1 className="text-2xl font-bold text-gray-900">User Profile</h1>
                <p className="text-gray-600">{profile.name} • {profile.email}</p>
              </div>
            </div>
            <div className="flex items-center space-x-4">
              <span className={`px-3 py-1 rounded-full text-sm font-medium ${getLevelColor(profile.current_level)}`}>
                Current Level: {profile.current_level.charAt(0).toUpperCase() + profile.current_level.slice(1)}
              </span>
              <button
                onClick={() => navigate('/roadmap')}
                className="bg-blue-600 text-white px-4 py-2 rounded-lg hover:bg-blue-700 text-sm"
              >
                <BookOpen className="h-4 w-4 mr-2 inline" />
                Continue Learning
              </button>
              <button
                onClick={() => navigate('/dashboard')}
                className="bg-green-600 text-white px-4 py-2 rounded-lg hover:bg-green-700 text-sm"
              >
                <Target className="h-4 w-4 mr-2 inline" />
                Dashboard
              </button>
              <button
                onClick={handleLogout}
                className="bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700 text-sm"
              >
                Logout
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Overall Statistics */}
        <div className="grid grid-cols-1 md:grid-cols-4 gap-6 mb-8">
          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center">
              <BookOpen className="h-8 w-8 text-blue-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Total Lessons</p>
                <p className="text-2xl font-bold text-gray-900">{profile.total_lessons_completed}</p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center">
              <Target className="h-8 w-8 text-green-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Activities Completed</p>
                <p className="text-2xl font-bold text-gray-900">{profile.total_activities_completed}</p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center">
              <TrendingUp className="h-8 w-8 text-purple-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Overall Progress</p>
                <p className="text-2xl font-bold text-gray-900">{profile.overall_progress.toFixed(1)}%</p>
                <p className="text-xs text-gray-500">
                  {Math.floor(profile.overall_progress / (100/3))} of 3 levels completed
                </p>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-lg shadow p-6">
            <div className="flex items-center">
              <Calendar className="h-8 w-8 text-orange-600" />
              <div className="ml-4">
                <p className="text-sm font-medium text-gray-600">Member Since</p>
                <p className="text-sm font-bold text-gray-900">
                  {new Date(profile.created_at).toLocaleDateString()}
                </p>
              </div>
            </div>
          </div>
        </div>

        {/* Level Breakdown */}
        <div className="bg-white rounded-lg shadow mb-8">
          <div className="px-6 py-4 border-b border-gray-200">
            <h2 className="text-lg font-medium text-gray-900">Level Progress</h2>
          </div>
          <div className="p-6">
            <div className="space-y-6">
              {Object.entries(profile.levels).map(([levelName, levelStats]: [string, LevelStats]) => (
                <div key={levelName} className="border rounded-lg p-4">
                  <div className="flex items-center justify-between mb-4">
                    <h3 className="text-lg font-medium text-gray-900 capitalize">{levelName} Level</h3>
                    <span className={`px-3 py-1 rounded-full text-sm font-medium ${getLevelColor(levelName)}`}>
                      {levelStats.completion_percentage.toFixed(1)}% Complete
                    </span>
                  </div>

                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                    <div className="text-center">
                      <p className="text-2xl font-bold text-gray-900">{levelStats.completed_topics}</p>
                      <p className="text-sm text-gray-600">Topics Completed</p>
                      <p className="text-xs text-gray-500">of {levelStats.total_required_topics} required</p>
                    </div>
                    <div className="text-center">
                      <p className="text-2xl font-bold text-gray-900">{levelStats.completed_activities}</p>
                      <p className="text-sm text-gray-600">Activities Completed</p>
                    </div>
                    <div className="text-center">
                      <p className="text-2xl font-bold text-gray-900">{levelStats.total_activities}</p>
                      <p className="text-sm text-gray-600">Total Activities</p>
                    </div>
                  </div>

                  <div className="w-full bg-gray-200 rounded-full h-2 mb-4">
                    <div
                      className={`h-2 rounded-full ${getProgressColor(levelStats.completion_percentage)}`}
                      style={{ width: `${levelStats.completion_percentage}%` }}
                    ></div>
                  </div>

                  {/* Curriculum Topics Progress */}
                  <div className="mb-4">
                    <h4 className="text-sm font-medium text-gray-900 mb-2">Required Topics:</h4>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                      {Object.entries(levelStats.topics_progress).map(([topicId, topicData]) => (
                        <div key={topicId} className="flex items-center space-x-2 text-sm">
                          {topicData.is_completed ? (
                            <CheckCircle className="h-4 w-4 text-green-600 flex-shrink-0" />
                          ) : topicData.exists ? (
                            <XCircle className="h-4 w-4 text-gray-400 flex-shrink-0" />
                          ) : (
                            <div className="h-4 w-4 rounded-full border-2 border-gray-300 flex-shrink-0"></div>
                          )}
                          <span className={`capitalize ${topicData.is_completed ? 'text-green-700 font-medium' : topicData.exists ? 'text-gray-700' : 'text-gray-500'}`}>
                            {topicId.replace('_', ' ')}
                          </span>
                          {!topicData.exists && (
                            <span className="text-xs text-gray-400">(not started)</span>
                          )}
                        </div>
                      ))}
                    </div>
                  </div>

                  <button
                    onClick={() => setSelectedLevel(selectedLevel === levelName ? null : levelName)}
                    className="text-primary-600 hover:text-primary-800 text-sm font-medium"
                  >
                    {selectedLevel === levelName ? 'Hide Details' : 'Show Lesson Details'}
                  </button>

                  {selectedLevel === levelName && (
                    <div className="mt-4 space-y-3">
                      {levelStats.lesson_details.map((lesson: LessonDetail) => (
                        <div key={lesson.module_id} className="border rounded p-3 bg-gray-50">
                          <div className="flex items-center justify-between mb-2">
                            <h4 className="font-medium text-gray-900">{lesson.title}</h4>
                            <div className="flex items-center space-x-2">
                              {lesson.is_completed ? (
                                <CheckCircle className="h-5 w-5 text-green-600" />
                              ) : (
                                <XCircle className="h-5 w-5 text-gray-400" />
                              )}
                              <span className="text-sm text-gray-600">
                                {lesson.completed_activities}/{lesson.total_activities} activities
                              </span>
                            </div>
                          </div>

                          {lesson.activities.length > 0 && (
                            <div className="space-y-2">
                              {lesson.activities.map((activity) => (
                                <div key={activity.index} className="flex items-center justify-between text-sm">
                                  <span className="text-gray-700">{activity.title}</span>
                                  <div className="flex items-center space-x-2">
                                    {activity.is_completed ? (
                                      <CheckCircle className="h-4 w-4 text-green-600" />
                                    ) : (
                                      <XCircle className="h-4 w-4 text-gray-400" />
                                    )}
                                    {activity.validation_result && (
                                      <span className="text-xs text-gray-500">
                                        {activity.validation_result.feedback}
                                      </span>
                                    )}
                                  </div>
                                </div>
                              ))}
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Recent Activity */}
        <div className="bg-white rounded-lg shadow">
          <div className="px-6 py-4 border-b border-gray-200">
            <h2 className="text-lg font-medium text-gray-900">Recent Activity</h2>
          </div>
          <div className="p-6">
            <div className="text-center text-gray-500">
              <BarChart3 className="h-12 w-12 mx-auto mb-4" />
              <p>Activity history will be displayed here</p>
              <p className="text-sm">Complete more lessons to see your learning journey!</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};

export default Profile;