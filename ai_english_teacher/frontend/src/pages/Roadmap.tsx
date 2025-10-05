import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { lessonsAPI, progressAPI } from '../services/api';
import toast from 'react-hot-toast';
import { Lock, CheckCircle, Play, Star, Trophy } from 'lucide-react';

interface Module {
  id: string;
  title: string;
  order: number;
  completed: boolean;
  current: boolean;
  locked: boolean;
}

interface RoadmapData {
  level: string;
  modules: Module[];
  progress_percentage: number;
  total_modules: number;
  completed_modules: number;
}

const Roadmap: React.FC = () => {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [roadmapData, setRoadmapData] = useState<RoadmapData | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [generatingLesson, setGeneratingLesson] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  useEffect(() => {
    loadRoadmapData();
  }, []);

  // Refresh roadmap data when window regains focus (e.g., when navigating back from lesson)
  useEffect(() => {
    const handleFocus = () => {
      loadRoadmapData();
    };

    window.addEventListener('focus', handleFocus);
    return () => window.removeEventListener('focus', handleFocus);
  }, []);

  // Also refresh when component becomes visible (navigation)
  useEffect(() => {
    const handleVisibilityChange = () => {
      if (!document.hidden) {
        loadRoadmapData();
      }
    };

    document.addEventListener('visibilitychange', handleVisibilityChange);
    return () => document.removeEventListener('visibilitychange', handleVisibilityChange);
  }, []);

  const loadRoadmapData = async () => {
    try {
      // Get user's progress to determine current level and completed modules
      const progressData = await progressAPI.getStats();
      const userLevel = user?.level || 'beginner';

      // Create roadmap based on curriculum
      const modules = generateCurriculumModules(userLevel, progressData);
      setRoadmapData({
        level: userLevel,
        modules,
        progress_percentage: progressData.completion_rate || 0,
        total_modules: modules.length,
        completed_modules: modules.filter(m => m.completed).length
      });
    } catch (error) {
      console.error('Error loading roadmap data:', error);
      toast.error('Failed to load roadmap data');
    } finally {
      setIsLoading(false);
    }
  };

  const generateCurriculumModules = (level: string, progressData: any): Module[] => {
    const curriculumModules = {
      beginner: [
        { id: 'nouns_basics', title: 'Nouns - Building Blocks', order: 1 },
        { id: 'pronouns_basics', title: 'Pronouns - Word Replacers', order: 2 },
        { id: 'present_simple', title: 'Present Simple - Daily Routines', order: 3 },
        { id: 'numbers_time', title: 'Numbers & Time - Practical Usage', order: 4 }
      ],
      intermediate: [
        { id: 'past_tenses', title: 'Past Tenses - Storytelling', order: 1 },
        { id: 'future_plans', title: 'Future Plans - Making Arrangements', order: 2 },
        { id: 'giving_directions', title: 'Giving Directions - Navigation', order: 3 },
        { id: 'food_and_restaurants', title: 'Food & Restaurants - Dining Out', order: 4 },
        { id: 'travel', title: 'Travel - Journey Vocabulary', order: 5 }
      ],
      advanced: [
        { id: 'idioms', title: 'Idioms - Figurative Language', order: 1 },
        { id: 'formal_business_english', title: 'Formal Business English', order: 2 },
        { id: 'debate_topics', title: 'Debate Topics - Critical Thinking', order: 3 },
        { id: 'literary_analysis', title: 'Literary Analysis - Text Study', order: 4 },
        { id: 'passive_voice', title: 'Passive Voice - Advanced Grammar', order: 5 }
      ]
    };

    const levelModules = curriculumModules[level as keyof typeof curriculumModules] || curriculumModules.beginner;
    const completedModuleIds = progressData.completed_modules || [];

    return levelModules.map((module, index) => {
      const isCompleted = completedModuleIds.includes(module.id);
      const isCurrent = !isCompleted && (index === 0 || levelModules[index - 1] && completedModuleIds.includes(levelModules[index - 1].id));

      return {
        ...module,
        completed: isCompleted,
        current: isCurrent,
        locked: !isCompleted && !isCurrent
      };
    });
  };

  const handleStartModule = async (module: Module) => {
    if (module.locked) {
      toast.error('Complete previous modules first!');
      return;
    }

    setGeneratingLesson(true);
    try {
      // Check if lesson already exists for this module
      const existingLessons = await lessonsAPI.getLessonsByModule(module.id);

      if (existingLessons.length > 0) {
        // Navigate to existing lesson
        const lesson = existingLessons[0]; // Get the most recent one
        toast.success(`Continuing ${module.title}!`);
        navigate(`/lesson/${lesson.id}`);
      } else {
        // Generate new lesson for this module
        const newLesson = await lessonsAPI.generateLesson(module.id);
        toast.success(`Starting ${module.title}!`);
        navigate(`/lesson/${newLesson.id}`);
      }
    } catch (error) {
      console.error('Error starting lesson:', error);
      toast.error('Failed to start lesson');
    } finally {
      setGeneratingLesson(false);
    }
  };

  const getModuleIcon = (module: Module) => {
    if (module.completed) return <CheckCircle className="h-8 w-8 text-green-500" />;
    if (module.current) return <Play className="h-8 w-8 text-blue-500" />;
    return <Lock className="h-8 w-8 text-gray-400" />;
  };

  const getModuleStyle = (module: Module) => {
    if (module.completed) {
      return 'bg-green-100 border-green-300 shadow-lg transform scale-105';
    }
    if (module.current) {
      return 'bg-blue-100 border-blue-300 shadow-lg animate-pulse';
    }
    return 'bg-gray-100 border-gray-300 opacity-60';
  };

  if (isLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100 flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
          <div className="flex items-center justify-between">
            <div>
              <h1 className="text-3xl font-bold text-gray-900 flex items-center">
                <Trophy className="h-8 w-8 text-yellow-500 mr-3" />
                English Learning Roadmap
              </h1>
              <p className="text-gray-600 mt-1">
                Level: <span className="font-semibold capitalize text-blue-600">{roadmapData?.level}</span>
                • Progress: <span className="font-semibold text-green-600">{roadmapData?.progress_percentage}%</span>
              </p>
            </div>
            <div className="flex items-center space-x-4">
              <div className="text-right">
                <p className="text-sm text-gray-600">Completed Modules</p>
                <p className="text-2xl font-bold text-green-600">
                  {roadmapData?.completed_modules}/{roadmapData?.total_modules}
                </p>
              </div>
              <button
                onClick={() => navigate('/dashboard')}
                className="btn-primary"
              >
                <Star className="h-4 w-4 mr-2" />
                View Stats
              </button>
              <button
                onClick={() => navigate('/profile')}
                className="btn-secondary"
              >
                <Trophy className="h-4 w-4 mr-2" />
                View Profile
              </button>
              <button
                onClick={handleLogout}
                className="btn-secondary bg-red-50 text-red-600 hover:bg-red-100 hover:text-red-700 border-red-200"
              >
                Logout
              </button>
            </div>
          </div>
        </div>
      </header>

      {/* Progress Bar */}
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        <div className="bg-white rounded-lg shadow-sm p-6 mb-8">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-xl font-semibold text-gray-900">Overall Progress</h2>
            <span className="text-sm text-gray-600">{roadmapData?.progress_percentage}% Complete</span>
          </div>
          <div className="w-full bg-gray-200 rounded-full h-3">
            <div
              className="bg-gradient-to-r from-blue-500 to-green-500 h-3 rounded-full transition-all duration-500 ease-out"
              style={{ width: `${roadmapData?.progress_percentage}%` }}
            ></div>
          </div>
        </div>

        {/* Roadmap Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {roadmapData?.modules.map((module, index) => (
            <div key={module.id} className="relative">
              {/* Connection Line */}
              {index < roadmapData.modules.length - 1 && (
                <div className="hidden lg:block absolute top-1/2 left-full w-6 h-0.5 bg-gray-300 transform -translate-y-1/2 z-0"></div>
              )}

              {/* Module Card */}
              <div
                className={`relative z-10 bg-white rounded-xl border-2 p-6 cursor-pointer transition-all duration-300 hover:shadow-lg ${getModuleStyle(module)}`}
                onClick={() => handleStartModule(module)}
              >
                {/* Module Number */}
                <div className="absolute -top-3 -left-3 w-8 h-8 bg-gray-800 text-white rounded-full flex items-center justify-center font-bold text-sm">
                  {module.order}
                </div>

                {/* Icon */}
                <div className="flex justify-center mb-4">
                  {getModuleIcon(module)}
                </div>

                {/* Title */}
                <h3 className="text-lg font-semibold text-gray-900 text-center mb-2">
                  {module.title}
                </h3>

                {/* Status */}
                <div className="text-center">
                  {module.completed && (
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-green-100 text-green-800">
                      <CheckCircle className="h-3 w-3 mr-1" />
                      Completed
                    </span>
                  )}
                  {module.current && (
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 text-blue-800">
                      <Play className="h-3 w-3 mr-1" />
                      Current
                    </span>
                  )}
                  {module.locked && (
                    <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-gray-100 text-gray-800">
                      <Lock className="h-3 w-3 mr-1" />
                      Locked
                    </span>
                  )}
                </div>

                {/* Progress Indicator for Current Module */}
                {module.current && (
                  <div className="mt-4">
                    <div className="w-full bg-gray-200 rounded-full h-2">
                      <div className="bg-blue-500 h-2 rounded-full w-1/4"></div>
                    </div>
                    <p className="text-xs text-gray-600 text-center mt-1">25% Complete</p>
                  </div>
                )}
              </div>
            </div>
          ))}
        </div>

        {/* Achievement Section */}
        {roadmapData && roadmapData.completed_modules > 0 && (
          <div className="mt-12 bg-white rounded-lg shadow-sm p-6">
            <h3 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
              <Star className="h-6 w-6 text-yellow-500 mr-2" />
              Recent Achievements
            </h3>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {roadmapData.modules.filter(m => m.completed).slice(-3).map((module) => (
                <div key={module.id} className="flex items-center p-3 bg-green-50 rounded-lg">
                  <CheckCircle className="h-5 w-5 text-green-500 mr-3" />
                  <span className="text-sm font-medium text-gray-900">{module.title}</span>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Loading Overlay */}
        {generatingLesson && (
          <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
            <div className="bg-white rounded-lg p-6 flex items-center space-x-4">
              <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-500"></div>
              <p className="text-gray-900">Generating your lesson...</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default Roadmap;