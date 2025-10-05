import React, { useState, useEffect, useRef } from 'react';
import { CheckCircle, Clock, Target, Award, X, Volume2, Mic, MicOff } from 'lucide-react';
import { ConfirmationContent } from '../types';
import VoiceInput from '../components/VoiceInput';
import toast from 'react-hot-toast';

interface LessonConfirmationProps {
  confirmationContent: ConfirmationContent;
  onConfirm: () => void;
  onCancel: () => void;
  isLoading?: boolean;
}

const LessonConfirmation: React.FC<LessonConfirmationProps> = ({
  confirmationContent,
  onConfirm,
  onCancel,
  isLoading = false
}) => {
  const [isSpeaking, setIsSpeaking] = useState(false);
  const [voiceCommand, setVoiceCommand] = useState('');
  const [isListeningForCommand, setIsListeningForCommand] = useState(false);
  const speechSynthesisRef = useRef<SpeechSynthesis | null>(null);

  useEffect(() => {
    // Initialize speech synthesis
    if ('speechSynthesis' in window) {
      speechSynthesisRef.current = window.speechSynthesis;
    }

    // Auto-start reading the confirmation content
    setTimeout(() => {
      speakConfirmationContent();
    }, 1000);

    return () => {
      if (speechSynthesisRef.current) {
        speechSynthesisRef.current.cancel();
      }
    };
  }, []);

  const speakText = (text: string) => {
    if (!speechSynthesisRef.current) {
      toast.error('Text-to-speech not supported in this browser');
      return;
    }

    // Cancel any ongoing speech
    speechSynthesisRef.current.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    utterance.rate = 0.9; // Slightly slower for clarity
    utterance.pitch = 1;
    utterance.volume = 0.8;

    utterance.onstart = () => setIsSpeaking(true);
    utterance.onend = () => setIsSpeaking(false);
    utterance.onerror = () => {
      setIsSpeaking(false);
      toast.error('Speech synthesis failed');
    };

    speechSynthesisRef.current.speak(utterance);
  };

  const speakConfirmationContent = () => {
    const content = `
      Welcome to your English learning session!

      ${confirmationContent.topic_overview}

      You will learn: ${confirmationContent.learning_objectives.join(', ')}

      Benefits include: ${confirmationContent.benefits.join(', ')}

      This lesson will take about ${confirmationContent.estimated_time} and is ${confirmationContent.difficulty_level} level.

      Say "yes", "confirm", "ok", or "start" to begin learning, or "no", "cancel", or "later" to go back.
    `;

    speakText(content);
  };

  const handleVoiceCommand = (command: string) => {
    const lowerCommand = command.toLowerCase().trim();
    setVoiceCommand(command);

    // Process confirmation commands
    const confirmCommands = ['yes', 'confirm', 'ok', 'start', 'begin', 'lets go', 'ready', 'sure', 'okay', 'alright'];
    const cancelCommands = ['no', 'cancel', 'later', 'not now', 'maybe later', 'back'];

    if (confirmCommands.some(cmd => lowerCommand.includes(cmd))) {
      toast.success('✅ Confirmed! Starting your lesson...');
      onConfirm();
    } else if (cancelCommands.some(cmd => lowerCommand.includes(cmd))) {
      toast.info('Going back to roadmap...');
      onCancel();
    } else {
      // Not a recognized command, provide feedback
      speakText(`I heard "${command}". Please say "yes" to confirm or "no" to cancel.`);
      setTimeout(() => setVoiceCommand(''), 2000);
    }
  };

  const toggleListening = () => {
    setIsListeningForCommand(!isListeningForCommand);
    if (!isListeningForCommand) {
      speakText('Listening for your command. Say "yes" to confirm or "no" to cancel.');
    }
  };

  const stopSpeaking = () => {
    if (speechSynthesisRef.current) {
      speechSynthesisRef.current.cancel();
      setIsSpeaking(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        {/* Header */}
        <div className="bg-gradient-to-r from-blue-600 to-purple-600 text-white p-6 rounded-t-lg">
          <div className="flex items-center justify-between">
            <div className="flex items-center space-x-3">
              <Target className="w-8 h-8" />
              <div>
                <h2 className="text-2xl font-bold">Ready to Start Learning?</h2>
                <p className="text-blue-100 mt-1">Listen to the overview or use voice commands</p>
              </div>
            </div>
            <div className="flex items-center space-x-2">
              <button
                onClick={speakConfirmationContent}
                disabled={isSpeaking}
                className="flex items-center px-3 py-2 bg-white bg-opacity-20 text-white rounded-lg hover:bg-opacity-30 transition-colors disabled:opacity-50"
                title="Replay audio overview"
              >
                <Volume2 className="w-5 h-5 mr-2" />
                {isSpeaking ? 'Speaking...' : 'Replay'}
              </button>
              <button
                onClick={onCancel}
                className="text-white hover:bg-white hover:bg-opacity-20 rounded-full p-2 transition-colors"
              >
                <X className="w-6 h-6" />
              </button>
            </div>
          </div>
        </div>

        {/* Content */}
        <div className="p-6 space-y-6">
          {/* Voice Command Section */}
          <div className="bg-purple-50 border border-purple-200 rounded-lg p-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-lg font-semibold text-purple-900 flex items-center">
                <Mic className="w-5 h-5 mr-2" />
                Voice Commands
              </h3>
              <button
                onClick={toggleListening}
                className={`flex items-center px-4 py-2 rounded-lg transition-colors ${
                  isListeningForCommand
                    ? 'bg-red-500 text-white hover:bg-red-600'
                    : 'bg-purple-600 text-white hover:bg-purple-700'
                }`}
              >
                {isListeningForCommand ? (
                  <>
                    <MicOff className="w-4 h-4 mr-2" />
                    Stop Listening
                  </>
                ) : (
                  <>
                    <Mic className="w-4 h-4 mr-2" />
                    Start Voice Command
                  </>
                )}
              </button>
            </div>

            {isListeningForCommand && (
              <VoiceInput
                value={voiceCommand}
                onChange={handleVoiceCommand}
                placeholder="Say 'yes' to confirm or 'no' to cancel..."
                className="mb-3"
                rows={2}
              />
            )}

            <div className="text-sm text-purple-700">
              <p className="font-medium mb-2">Voice Commands:</p>
              <div className="grid grid-cols-2 gap-2 text-xs">
                <div><strong>Confirm:</strong> yes, confirm, ok, start, begin</div>
                <div><strong>Cancel:</strong> no, cancel, later, not now</div>
              </div>
            </div>
          </div>

          {/* Topic Overview */}
          <div className="bg-blue-50 border-l-4 border-blue-500 p-4 rounded-r-lg">
            <h3 className="text-lg font-semibold text-blue-900 mb-2">What You'll Learn</h3>
            <p className="text-blue-800 leading-relaxed">{confirmationContent.topic_overview}</p>
          </div>

          {/* Learning Objectives */}
          <div className="bg-green-50 border-l-4 border-green-500 p-4 rounded-r-lg">
            <h3 className="text-lg font-semibold text-green-900 mb-3 flex items-center">
              <CheckCircle className="w-5 h-5 mr-2" />
              Learning Objectives
            </h3>
            <ul className="space-y-2">
              {confirmationContent.learning_objectives.map((objective, index) => (
                <li key={index} className="flex items-start text-green-800">
                  <CheckCircle className="w-4 h-4 mt-0.5 mr-3 text-green-600 flex-shrink-0" />
                  <span>{objective}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Benefits */}
          <div className="bg-orange-50 border-l-4 border-orange-500 p-4 rounded-r-lg">
            <h3 className="text-lg font-semibold text-orange-900 mb-3 flex items-center">
              <Award className="w-5 h-5 mr-2" />
              Benefits You'll Gain
            </h3>
            <ul className="space-y-2">
              {confirmationContent.benefits.map((benefit, index) => (
                <li key={index} className="flex items-start text-orange-800">
                  <Award className="w-4 h-4 mt-0.5 mr-3 text-orange-600 flex-shrink-0" />
                  <span>{benefit}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Time and Difficulty */}
          <div className="bg-gray-50 border border-gray-200 rounded-lg p-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="flex items-center space-x-3">
                <Clock className="w-5 h-5 text-gray-600" />
                <div>
                  <p className="text-sm text-gray-600">Estimated Time</p>
                  <p className="font-semibold text-gray-900">{confirmationContent.estimated_time}</p>
                </div>
              </div>
              <div className="flex items-center space-x-3">
                <Target className="w-5 h-5 text-gray-600" />
                <div>
                  <p className="text-sm text-gray-600">Difficulty Level</p>
                  <p className="font-semibold text-gray-900">{confirmationContent.difficulty_level}</p>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Footer */}
        <div className="bg-gray-50 px-6 py-4 rounded-b-lg flex justify-end space-x-3">
          <button
            onClick={onCancel}
            className="px-6 py-2 border border-gray-300 text-gray-700 rounded-lg hover:bg-gray-50 transition-colors font-medium"
            disabled={isLoading}
          >
            Maybe Later
          </button>
          <button
            onClick={onConfirm}
            className="px-6 py-2 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-lg hover:from-blue-700 hover:to-purple-700 transition-colors font-medium flex items-center space-x-2"
            disabled={isLoading}
          >
            {isLoading ? (
              <>
                <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                <span>Starting Lesson...</span>
              </>
            ) : (
              <>
                <CheckCircle className="w-4 h-4" />
                <span>Start Learning</span>
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
};

export default LessonConfirmation;