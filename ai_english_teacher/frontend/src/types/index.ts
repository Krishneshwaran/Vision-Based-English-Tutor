export interface User {
  id: string;
  google_id: string;
  email: string;
  name: string;
  picture?: string;
  level?: 'beginner' | 'intermediate' | 'advanced';
  created_at: string;
  last_login: string;
}

export interface Lesson {
  id: string;
  user_id: string;
  level: string;
  title: string; // Changed from topic to match backend
  content: {
    objective: string;
    vocabulary: string[];
    grammar_focus: string;
    explanation: string;
    examples: string[];
    dialogue: string;
    tips: string[];
  };
  activities: Activity[];
  created_at: string;
  is_completed: boolean;
  audio_urls?: {
    explanation?: string;
    dialogue?: string;
    examples?: string[];
  };
}

export interface Activity {
  id: string;
  type: 'vocabulary_matching' | 'fill_blanks' | 'listening' | 'sentence_formation' | 'role_play' | 'grammar_exercise' | 'debate' | 'writing' | 'presentation' | 'multiple_choice' | 'sentence_correction' | 'tense_transformation' | 'story_completion';
  title: string;
  description: string;
  instruction?: string;
  items?: string[];
  words?: string[];
  sentences?: string[];
  scenario?: string;
  focus?: string;
  word_count?: number;
  slides?: number;
  topic?: string;
  // New curriculum-based activity properties
  options?: string[];
  text?: string;
  correct_answers?: string[];
  incorrect_sentences?: string[];
  correct_sentences?: string[];
  hints?: string[];
  story_starter?: string;
  requirements?: string;
  validation_type?: string;
  required_completions?: number;
  current_progress?: number;
  is_completed?: boolean;
  user_input?: string;
  validation_result?: {
    is_valid: boolean;
    feedback: string;
    validated_at: string;
  };
}

export interface Progress {
  id: string;
  user_id: string;
  lesson_id: string;
  completed_at: string;
  score: number;
  summary: Record<string, any>;
  activities_completed: string[];
}

export interface AuthContextType {
  user: User | null;
  token: string | null;
  login: (token: string, userData: any) => void;
  logout: () => void;
  refreshUser: () => Promise<void>;
  isAuthenticated: boolean;
}