import axios from 'axios';
import { User, Lesson, Progress, UserProfile } from '../types';

const API_BASE_URL = 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('auth_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor to handle errors
api.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem('auth_token');
      localStorage.removeItem('auth_user');
      window.location.href = '/';
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  googleLogin: () => {
    window.location.href = `${API_BASE_URL}/auth/google/login`;
  },

  setUserLevel: async (level: string) => {
    const response = await api.post('/auth/set-level', { level });
    return response.data;
  },

  getCurrentUser: async (): Promise<User> => {
    const response = await api.get('/auth/me');
    return response.data;
  },

  getUserProfile: async (): Promise<UserProfile> => {
    const response = await api.get('/auth/profile');
    return response.data;
  },
};

export const lessonsAPI = {
  generateLesson: async (moduleId?: string): Promise<Lesson> => {
    const url = moduleId ? `/lessons/generate?module_id=${moduleId}` : '/lessons/generate';
    const response = await api.get(url);
    return response.data;
  },

  getLessons: async (limit = 10): Promise<Lesson[]> => {
    const response = await api.get(`/lessons?limit=${limit}`);
    return response.data;
  },

  getLessonsByModule: async (moduleId: string): Promise<Lesson[]> => {
    const response = await api.get(`/lessons?module_id=${moduleId}`);
    return response.data;
  },

  getLesson: async (lessonId: string): Promise<Lesson> => {
    const response = await api.get(`/lessons/${lessonId}`);
    return response.data;
  },

  completeLesson: async (lessonId: string) => {
    const response = await api.post(`/lessons/${lessonId}/complete`);
    return response.data;
  },

  validateActivity: async (activityId: string, userInput: string) => {
    const response = await api.post('/lessons/validate-activity', {
      activity_id: activityId,
      user_input: userInput
    });
    return response.data;
  },

  getLessonConfirmation: async (lessonId: string) => {
    const response = await api.get(`/lessons/${lessonId}/confirmation`);
    return response.data;
  },

  confirmLesson: async (lessonId: string) => {
    const response = await api.post(`/lessons/${lessonId}/confirmation`);
    return response.data;
  },
};

export const progressAPI = {
  getProgress: async (limit = 20): Promise<Progress[]> => {
    const response = await api.get(`/progress?limit=${limit}`);
    return response.data;
  },

  getStats: async () => {
    const response = await api.get('/progress/stats');
    return response.data;
  },

  updateActivityProgress: async (lessonId: string, activityId: string) => {
    const response = await api.post(`/progress/activity/${lessonId}`, { activity_id: activityId });
    return response.data;
  },
};

export default api;