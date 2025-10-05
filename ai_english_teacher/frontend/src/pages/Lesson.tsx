import React, { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { lessonsAPI, progressAPI } from '../services/api';
import toast from 'react-hot-toast';
import { ArrowLeft, Play, Volume2, CheckCircle, X } from 'lucide-react';
import { Lesson as LessonType, Activity } from '../types';
import VoiceInput from '../components/VoiceInput';
import LessonConfirmation from './LessonConfirmation';

const Lesson: React.FC = () => {
  const { logout, refreshUser } = useAuth();
  const { lessonId } = useParams<{ lessonId: string }>();
  const navigate = useNavigate();
  const [lesson, setLesson] = useState<LessonType | null>(null);
  const [currentActivity, setCurrentActivity] = useState<Activity | null>(null);
  const [completedActivities, setCompletedActivities] = useState<string[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [activityInput, setActivityInput] = useState('');
  const [activityFeedback, setActivityFeedback] = useState<{isCorrect: boolean; message: string} | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [showConfirmation, setShowConfirmation] = useState(false);
  const [isConfirming, setIsConfirming] = useState(false);

  const handleLogout = () => {
    logout();
    navigate('/');
  };

  useEffect(() => {
    if (lessonId && lessonId !== 'undefined') {
      loadLesson();
    } else {
      console.error('Invalid lesson ID:', lessonId);
      toast.error('Invalid lesson ID');
      navigate('/roadmap');
    }
  }, [lessonId]);

  const loadLesson = async () => {
    try {
      const lessonData = await lessonsAPI.getLesson(lessonId!);
      setLesson(lessonData);

      // Check if lesson is confirmed
      if (!lessonData.is_confirmed) {
        setShowConfirmation(true);
        setIsLoading(false);
        return;
      }

      // Lesson is confirmed, proceed with normal loading
      loadLessonContent(lessonData);
    } catch (error) {
      console.error('Error loading lesson:', error);
      toast.error('Failed to load lesson');
    } finally {
      if (!showConfirmation) {
        setIsLoading(false);
      }
    }
  };

  const loadLessonContent = (lessonData: LessonType) => {
    // Restore completed activities and user inputs
    const completedActivityIds: string[] = [];
    lessonData.activities.forEach((activity: Activity) => {
      if (activity.is_completed) {
        completedActivityIds.push(activity.id);
      }
      // Restore user input if it exists
      if (activity.user_input) {
        // If this is the first incomplete activity, set it as current and restore input
        if (!activity.is_completed && currentActivity === null) {
          setCurrentActivity(activity);
          setActivityInput(activity.user_input);
          // Restore feedback if it exists
          if (activity.validation_result) {
            setActivityFeedback({
              isCorrect: activity.validation_result.is_valid,
              message: activity.validation_result.feedback
            });
          }
        }
      }
    });

    setCompletedActivities(completedActivityIds);

    // If no current activity set, start with first incomplete activity
    if (!currentActivity && lessonData.activities.length > 0) {
      const firstIncomplete = lessonData.activities.find((activity: Activity) => !activity.is_completed);
      if (firstIncomplete) {
        setCurrentActivity(firstIncomplete);
      } else {
        // All activities completed, start with first activity
        setCurrentActivity(lessonData.activities[0]);
      }
    }
  };

  const handleConfirmLesson = async () => {
    if (!lessonId || !lesson) return;

    setIsConfirming(true);
    try {
      await lessonsAPI.confirmLesson(lessonId);
      setShowConfirmation(false);
      // Reload lesson data to get updated confirmation status
      const updatedLessonData = await lessonsAPI.getLesson(lessonId);
      setLesson(updatedLessonData);
      // Now load the lesson content
      loadLessonContent(updatedLessonData);
      setIsLoading(false);
      toast.success('Lesson confirmed! Let\'s start learning!');
    } catch (error) {
      console.error('Error confirming lesson:', error);
      toast.error('Failed to confirm lesson');
    } finally {
      setIsConfirming(false);
    }
  };

  const handleCancelConfirmation = () => {
    setShowConfirmation(false);
    navigate('/roadmap');
  };

  const playAudio = (audioUrl: string) => {
    const audio = new Audio(audioUrl);
    audio.play().catch(error => {
      console.error('Error playing audio:', error);
      toast.error('Failed to play audio');
    });
  };

  const completeActivity = async (activityId: string) => {
    try {
      await progressAPI.updateActivityProgress(lessonId!, activityId);
      setCompletedActivities(prev => [...prev, activityId]);
      toast.success('Activity completed!');

      // Check if all activities are completed
      if (lesson && completedActivities.length + 1 >= lesson.activities.length) {
        // All activities completed, mark lesson as complete
        await completeLesson();
        return;
      }

      // Move to next activity
      if (lesson && currentActivity) {
        const currentIndex = lesson.activities.findIndex(a => a.id === activityId);
        if (currentIndex < lesson.activities.length - 1) {
          setCurrentActivity(lesson.activities[currentIndex + 1]);
        }
      }
    } catch (error) {
      console.error('Error completing activity:', error);
      toast.error('Failed to complete activity');
    }
  };

  const submitActivity = async () => {
    if (!currentActivity || !activityInput.trim()) return;

    setIsSubmitting(true);
    try {
      const result = await lessonsAPI.validateActivity(currentActivity.id, activityInput);
      setActivityFeedback({
        isCorrect: result.is_valid,
        message: result.feedback
      });

      if (result.is_valid) {
        // Auto-complete the activity if validation passes
        setTimeout(() => {
          completeActivity(currentActivity.id);
          setActivityInput('');
          setActivityFeedback(null);
        }, 2000);
      }
    } catch (error) {
      console.error('Error validating activity:', error);
      toast.error('Failed to validate answer');
    } finally {
      setIsSubmitting(false);
    }
  };

  const completeLesson = async () => {
    try {
      const response = await lessonsAPI.completeLesson(lessonId!);

      // Check for level progression
      if (response.level_advanced) {
        toast.success(`🎉 Congratulations! You've advanced to ${response.new_level.charAt(0).toUpperCase() + response.new_level.slice(1)} level!`, {
          duration: 5000
        });
        // Refresh user data to get updated level
        await refreshUser();
        // Navigate to dashboard to see new level
        setTimeout(() => {
          navigate('/dashboard');
        }, 3000);
      } else if (response.level_completed) {
        toast.success('🎉 Congratulations! You\'ve completed all levels!', {
          duration: 5000
        });
        // Refresh user data
        await refreshUser();
        // Navigate to dashboard for final completion
        setTimeout(() => {
          navigate('/dashboard');
        }, 3000);
      } else {
        toast.success('Lesson completed! 🎉');
        // Navigate back to roadmap after a short delay
        setTimeout(() => {
          navigate('/roadmap');
        }, 2000);
      }
    } catch (error) {
      console.error('Error completing lesson:', error);
      toast.error('Failed to complete lesson');
    }
  };

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    );
  }

  if (!lesson) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="text-center">
          <h2 className="text-2xl font-semibold text-gray-900 mb-4">Lesson not found</h2>
          <button onClick={() => navigate('/roadmap')} className="btn-primary">
            Back to Roadmap
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Confirmation Dialog */}
      {showConfirmation && lesson?.confirmation_content && (
        <LessonConfirmation
          confirmationContent={lesson.confirmation_content}
          onConfirm={handleConfirmLesson}
          onCancel={handleCancelConfirmation}
          isLoading={isConfirming}
        />
      )}

      {/* Header */}
      <header className="bg-white shadow-sm border-b border-gray-200">
        <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between py-4">
            <button
              onClick={() => navigate('/roadmap')}
              className="flex items-center text-gray-600 hover:text-gray-900"
            >
              <ArrowLeft className="h-5 w-5 mr-2" />
              Back to Roadmap
            </button>
            <h1 className="text-xl font-semibold text-gray-900">{lesson.title}</h1>
            <button
              onClick={handleLogout}
              className="btn-secondary bg-red-50 text-red-600 hover:bg-red-100 hover:text-red-700 border-red-200"
            >
              Logout
            </button>
          </div>
        </div>
      </header>

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {/* Lesson Content */}
        <div className="card mb-8">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-2xl font-semibold text-gray-900">Lesson Content</h2>
            {lesson.audio_urls && (
              <button
                onClick={() => {
                  // Play all available audio in sequence
                  const audioPromises = [];
                  if (lesson.audio_urls?.explanation) {
                    audioPromises.push(playAudio(`http://localhost:8000${lesson.audio_urls.explanation}`));
                  }
                  if (lesson.audio_urls?.examples) {
                    lesson.audio_urls.examples.forEach((audioUrl, index) => {
                      setTimeout(() => playAudio(`http://localhost:8000${audioUrl}`), (audioPromises.length + index) * 3000);
                    });
                  }
                }}
                className="flex items-center px-4 py-2 bg-purple-50 text-purple-600 rounded-md hover:bg-purple-100 transition-colors"
              >
                <Volume2 className="h-5 w-5 mr-2" />
                Listen to Full Lesson
              </button>
            )}
          </div>

          <div className="space-y-6">
            {lesson.definition && (
              <div>
                <h3 className="text-lg font-medium text-gray-900 mb-2">Definition</h3>
                <p className="text-gray-700">{lesson.definition}</p>
              </div>
            )}

            {lesson.explanation && (
              <div>
                <div className="flex items-center justify-between mb-2">
                  <h3 className="text-lg font-medium text-gray-900">Explanation</h3>
                  {(() => {
                    const explanationUrl = lesson.audio_urls?.explanation;
                    return explanationUrl ? (
                      <button
                        onClick={() => playAudio(`http://localhost:8000${explanationUrl}`)}
                        className="flex items-center px-3 py-1 bg-blue-50 text-blue-600 rounded-md hover:bg-blue-100 transition-colors"
                      >
                        <Volume2 className="h-4 w-4 mr-1" />
                        Listen
                      </button>
                    ) : null;
                  })()}
                </div>
                <p className="text-gray-700 whitespace-pre-line">{lesson.explanation}</p>
              </div>
            )}

            {lesson.examples && lesson.examples.length > 0 && (
              <div>
                <div className="flex items-center justify-between mb-2">
                  <h3 className="text-lg font-medium text-gray-900">Examples</h3>
                  {lesson.audio_urls?.examples && lesson.audio_urls.examples.length > 0 && (
                    <button
                      onClick={() => {
                        // Play all example audios in sequence
                        lesson.audio_urls!.examples!.forEach((audioUrl, index) => {
                          setTimeout(() => playAudio(`http://localhost:8000${audioUrl}`), index * 2000);
                        });
                      }}
                      className="flex items-center px-3 py-1 bg-green-50 text-green-600 rounded-md hover:bg-green-100 transition-colors"
                    >
                      <Volume2 className="h-4 w-4 mr-1" />
                      Listen to Examples
                    </button>
                  )}
                </div>
                <ul className="list-disc list-inside space-y-1">
                  {lesson.examples.map((example, index) => (
                    <li key={index} className="text-gray-700 flex items-center justify-between">
                      <span>{example}</span>
                      {lesson.audio_urls?.examples && lesson.audio_urls.examples[index] && (
                        <button
                          onClick={() => playAudio(`http://localhost:8000${lesson.audio_urls!.examples![index]}`)}
                          className="ml-2 p-1 text-blue-500 hover:text-blue-700 transition-colors"
                          title="Listen to this example"
                        >
                          <Volume2 className="h-3 w-3" />
                        </button>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            )}

            {lesson.usage_patterns && lesson.usage_patterns.length > 0 && (
              <div>
                <h3 className="text-lg font-medium text-gray-900 mb-2">Usage Patterns</h3>
                <ul className="list-disc list-inside space-y-1">
                  {lesson.usage_patterns.map((pattern, index) => (
                    <li key={index} className="text-gray-700">{pattern}</li>
                  ))}
                </ul>
              </div>
            )}

            {lesson.content && (
              <div>
                <h3 className="text-lg font-medium text-gray-900 mb-2">Content</h3>
                <p className="text-gray-700 whitespace-pre-line">{lesson.content}</p>
              </div>
            )}
          </div>
        </div>

        {/* Current Activity */}
        {currentActivity && (
          <div className="card mb-8">
            <h2 className="text-2xl font-semibold text-gray-900 mb-4">Current Activity</h2>

            <div className="space-y-4">
              <div>
                <h3 className="text-lg font-medium text-gray-900">{currentActivity.title}</h3>
                <p className="text-gray-600 mt-1">{currentActivity.description}</p>
              </div>

              {/* Activity Input based on type */}
              <div className="space-y-4">
                {currentActivity.type === 'multiple_choice' && currentActivity.options && (
                  <div>
                    <p className="text-sm text-gray-600 mb-2">Choose the correct answer:</p>
                    <div className="space-y-2">
                      {currentActivity.options.map((option: string, index: number) => (
                        <label key={index} className="flex items-center space-x-2">
                          <input
                            type="radio"
                            name="activity-answer"
                            value={option}
                            onChange={(e) => setActivityInput(e.target.value)}
                            className="text-primary-600 focus:ring-primary-500"
                          />
                          <span className="text-gray-700">{option}</span>
                        </label>
                      ))}
                    </div>
                  </div>
                )}

                {currentActivity.type === 'fill_blanks' && (
                  <div>
                    <p className="text-sm text-gray-600 mb-2">Fill in the blanks with the correct past tense forms:</p>
                    <div className="bg-gray-50 p-4 rounded-lg">
                      <p className="text-gray-700 mb-3">{currentActivity.text}</p>
                      <VoiceInput
                        value={activityInput}
                        onChange={setActivityInput}
                        placeholder="Write the completed story with correct past tense forms..."
                        className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                        rows={4}
                      />
                    </div>
                  </div>
                )}

                {currentActivity.type === 'sentence_correction' && currentActivity.incorrect_sentences && (
                  <div>
                    <p className="text-sm text-gray-600 mb-2">Correct the mistakes in these sentences:</p>
                    <div className="space-y-3 mb-4">
                      {currentActivity.incorrect_sentences.map((sentence: string, index: number) => (
                        <div key={index} className="bg-red-50 p-3 rounded-lg border-l-4 border-red-400">
                          <p className="text-red-800 font-medium">Incorrect: {sentence}</p>
                        </div>
                      ))}
                    </div>
                    <VoiceInput
                      value={activityInput}
                      onChange={setActivityInput}
                      placeholder="Write the corrected sentences..."
                      className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                      rows={6}
                    />
                  </div>
                )}

                {currentActivity.type === 'tense_transformation' && currentActivity.sentences && (
                  <div>
                    <p className="text-sm text-gray-600 mb-2">Change these present tense sentences to appropriate past tenses:</p>
                    <div className="space-y-2 mb-4">
                      {currentActivity.sentences.map((sentence: string, index: number) => (
                        <div key={index} className="bg-blue-50 p-3 rounded-lg">
                          <p className="text-blue-800">{sentence}</p>
                          {currentActivity.hints && currentActivity.hints[index] && (
                            <p className="text-blue-600 text-sm mt-1">💡 {currentActivity.hints[index]}</p>
                          )}
                        </div>
                      ))}
                    </div>
                    <VoiceInput
                      value={activityInput}
                      onChange={setActivityInput}
                      placeholder="Write the sentences in past tense..."
                      className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                      rows={6}
                    />
                  </div>
                )}

                {currentActivity.type === 'story_completion' && (
                  <div>
                    <p className="text-sm text-gray-600 mb-2">Complete this story using different past tenses:</p>
                    <div className="bg-green-50 p-4 rounded-lg mb-4">
                      <p className="text-green-800 font-medium">{currentActivity.story_starter}</p>
                      {currentActivity.requirements && (
                        <p className="text-green-600 text-sm mt-2">📝 {currentActivity.requirements}</p>
                      )}
                    </div>
                    <VoiceInput
                      value={activityInput}
                      onChange={setActivityInput}
                      placeholder="Continue the story using past simple, past continuous, and past perfect tenses..."
                      className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                      rows={8}
                    />
                  </div>
                )}

                {/* Default input for other activity types */}
                {![
                  'multiple_choice',
                  'fill_blanks',
                  'sentence_correction',
                  'tense_transformation',
                  'story_completion'
                ].includes(currentActivity.type) && (
                  <VoiceInput
                    value={activityInput}
                    onChange={setActivityInput}
                    placeholder="Enter your answer here..."
                    className="w-full p-3 border border-gray-300 rounded-lg focus:ring-2 focus:ring-primary-500 focus:border-transparent"
                    rows={4}
                  />
                )}
              </div>

              {/* Submit Button */}
              {activityInput.trim() && (
                <div className="flex space-x-4">
                  <button
                    onClick={submitActivity}
                    disabled={isSubmitting}
                    className="btn-primary"
                  >
                    {isSubmitting ? (
                      <>
                        <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white mr-2"></div>
                        Checking...
                      </>
                    ) : (
                      <>
                        <CheckCircle className="h-4 w-4 mr-2" />
                        Submit Answer
                      </>
                    )}
                  </button>
                </div>
              )}

              {/* Feedback Display */}
              {activityFeedback && (
                <div className={`p-4 rounded-lg ${activityFeedback.isCorrect ? 'bg-green-50 border border-green-200' : 'bg-red-50 border border-red-200'}`}>
                  <div className="flex items-start space-x-2">
                    {activityFeedback.isCorrect ? (
                      <CheckCircle className="h-5 w-5 text-green-600 mt-0.5" />
                    ) : (
                      <X className="h-5 w-5 text-red-600 mt-0.5" />
                    )}
                    <div>
                      <p className={`font-medium ${activityFeedback.isCorrect ? 'text-green-800' : 'text-red-800'}`}>
                        {activityFeedback.isCorrect ? 'Great job!' : 'Not quite right'}
                      </p>
                      <p className={`text-sm mt-1 ${activityFeedback.isCorrect ? 'text-green-700' : 'text-red-700'}`}>
                        {activityFeedback.message}
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {/* Mark as Complete (only show if no input required or after feedback) */}
              {(!activityInput.trim() || activityFeedback) && (
                <div className="flex space-x-4 pt-4 border-t border-gray-200">
                  <button
                    onClick={() => completeActivity(currentActivity.id)}
                    className="btn-secondary"
                  >
                    <CheckCircle className="h-4 w-4 mr-2" />
                    Mark as Complete
                  </button>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Progress */}
        <div className="card">
          <h2 className="text-2xl font-semibold text-gray-900 mb-4">Progress</h2>

          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <span className="text-gray-700">
                Completed Activities: {completedActivities.length} / {lesson.activities.length}
              </span>
              <span className="text-sm text-gray-500">
                {Math.round((completedActivities.length / lesson.activities.length) * 100)}%
              </span>
            </div>

            <div className="w-full bg-gray-200 rounded-full h-2">
              <div
                className="bg-primary-600 h-2 rounded-full transition-all duration-300"
                style={{ width: `${(completedActivities.length / lesson.activities.length) * 100}%` }}
              ></div>
            </div>

            {completedActivities.length === lesson.activities.length && (
              <button
                onClick={completeLesson}
                className="w-full btn-primary text-lg py-3"
              >
                Complete Lesson
              </button>
            )}
          </div>
        </div>
      </main>
    </div>
  );
};

export default Lesson;