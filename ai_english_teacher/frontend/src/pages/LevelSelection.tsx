import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { authAPI } from '../services/api';
import toast from 'react-hot-toast';
import { BookOpen, Users, Zap } from 'lucide-react';

const LevelSelection: React.FC = () => {
  const { user, refreshUser } = useAuth();
  const navigate = useNavigate();
  const [selectedLevel, setSelectedLevel] = useState<string>('');
  const [isLoading, setIsLoading] = useState(false);

  const levels = [
    {
      id: 'beginner',
      title: 'Beginner',
      description: 'Start your English journey with basic vocabulary, greetings, and simple sentences.',
      icon: BookOpen,
      features: ['Basic vocabulary', 'Simple conversations', 'Everyday phrases', 'Phonics practice']
    },
    {
      id: 'intermediate',
      title: 'Intermediate',
      description: 'Build on your foundation with more complex grammar and everyday communication.',
      icon: Users,
      features: ['Past & future tenses', 'Professional vocabulary', 'Complex sentences', 'Cultural topics']
    },
    {
      id: 'advanced',
      title: 'Advanced',
      description: 'Master advanced English with academic writing, debates, and professional communication.',
      icon: Zap,
      features: ['Academic writing', 'Public speaking', 'Business English', 'Literature analysis']
    }
  ];

  const handleLevelSelect = async (level: string) => {
    console.log('Level selected:', level);
    setSelectedLevel(level);
    setIsLoading(true);

    try {
      console.log('Calling authAPI.setUserLevel...');
      const response = await authAPI.setUserLevel(level);
      console.log('API response:', response);
      
      console.log('Refreshing user data...');
      await refreshUser();
      
      console.log('Navigating to roadmap...');
      toast.success(`Welcome to ${level} level!`);
      navigate('/roadmap');
    } catch (error) {
      console.error('Error setting level:', error);
      toast.error('Failed to set level. Please try again.');
      setSelectedLevel('');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-primary-50 to-primary-100 py-12 px-4">
      <div className="max-w-4xl mx-auto">
        <div className="text-center mb-12">
          <h1 className="text-4xl font-bold text-gray-900 mb-4">
            Welcome, {user?.name}!
          </h1>
          <p className="text-xl text-gray-600 mb-8">
            Choose your English proficiency level to get started with personalized lessons
          </p>
        </div>

        <div className="grid md:grid-cols-3 gap-8">
          {levels.map((level) => {
            const Icon = level.icon;
            return (
              <div
                key={level.id}
                className={`card cursor-pointer transition-all duration-200 hover:shadow-lg ${
                  selectedLevel === level.id ? 'ring-2 ring-primary-500 bg-primary-50' : ''
                }`}
                onClick={() => !isLoading && handleLevelSelect(level.id)}
              >
                <div className="text-center mb-6">
                  <div className="mx-auto h-16 w-16 bg-primary-100 rounded-full flex items-center justify-center mb-4">
                    <Icon className="h-8 w-8 text-primary-600" />
                  </div>
                  <h3 className="text-2xl font-semibold text-gray-900 mb-2">
                    {level.title}
                  </h3>
                  <p className="text-gray-600">
                    {level.description}
                  </p>
                </div>

                <ul className="space-y-2">
                  {level.features.map((feature, index) => (
                    <li key={index} className="flex items-center text-sm text-gray-600">
                      <div className="w-2 h-2 bg-primary-400 rounded-full mr-3"></div>
                      {feature}
                    </li>
                  ))}
                </ul>

                <button
                  className={`w-full mt-6 btn-primary ${
                    selectedLevel === level.id && isLoading ? 'opacity-50 cursor-not-allowed' : ''
                  }`}
                  disabled={isLoading}
                  onClick={(e) => {
                    e.stopPropagation();
                    handleLevelSelect(level.id);
                  }}
                >
                  {selectedLevel === level.id && isLoading ? 'Setting up...' : `Choose ${level.title}`}
                </button>
              </div>
            );
          })}
        </div>

        <div className="text-center mt-12">
          <p className="text-gray-500">
            Don't worry! You can change your level later in your profile settings.
          </p>
        </div>
      </div>
    </div>
  );
};

export default LevelSelection;