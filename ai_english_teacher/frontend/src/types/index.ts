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
  title: string;
  content: string; // Concatenated explanation and examples as string
  definition?: string; // Curriculum lesson definition
  explanation?: string; // Detailed explanation
  examples?: string[]; // Example sentences/phrases
  usage_patterns?: string[]; // Common usage patterns
  activities: Activity[];
  created_at: string;
  is_completed: boolean;
  module_id?: string; // Curriculum module ID
  order?: number; // Module order
  audio_urls?: {
    explanation?: string;
    dialogue?: string;
    examples?: string[];
  };
  is_confirmed?: boolean;
  confirmation_content?: ConfirmationContent;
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

export interface ConfirmationContent {
  topic_overview: string;
  learning_objectives: string[];
  benefits: string[];
  estimated_time: string;
  difficulty_level: string;
}

export interface LessonDetail {
  module_id: string;
  title: string;
  is_completed: boolean;
  completed_at?: string;
  total_activities: number;
  completed_activities: number;
  activities: ActivityDetail[];
}

export interface LevelStats {
  level_name: string;
  total_required_topics: number;
  completed_topics: number;
  total_lessons: number;
  completed_lessons: number;
  total_activities: number;
  completed_activities: number;
  lesson_details: LessonDetail[];
  completion_percentage: number;
  topics_progress: Record<string, {
    is_completed: boolean;
    exists: boolean;
  }>;
}

export interface UserProfile {
  user_id: string;
  email: string;
  name: string;
  current_level: string;
  levels: Record<string, LevelStats>;
  total_lessons_completed: number;
  total_activities_completed: number;
  overall_progress: number;
  created_at: string;
  last_active?: string;
}