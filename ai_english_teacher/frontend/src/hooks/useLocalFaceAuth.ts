import { useState, useCallback, useEffect } from 'react';
import { localFaceRecognition } from '../services/localFaceRecognition';

export const useLocalFaceAuth = () => {
  const [isInitialized, setIsInitialized] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Initialize face recognition models
  useEffect(() => {
    const init = async () => {
      try {
        setIsLoading(true);
        await localFaceRecognition.loadModels();
        setIsInitialized(true);
        setError(null);
      } catch (err) {
        setError(err instanceof Error ? err.message : 'Failed to initialize face recognition');
      } finally {
        setIsLoading(false);
      }
    };

    init();
  }, []);

  // Register face locally
  const registerFace = useCallback(async (
    userId: string,
    userEmail: string,
    userName: string,
    imageData: string
  ): Promise<boolean> => {
    if (!isInitialized) {
      setError('Face recognition not initialized');
      return false;
    }

    try {
      setIsLoading(true);
      setError(null);
      const success = await localFaceRecognition.registerFaceLocally(
        userId, userEmail, userName, imageData
      );
      return success;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Registration failed');
      return false;
    } finally {
      setIsLoading(false);
    }
  }, [isInitialized]);

  // Authenticate face locally
  const authenticateFace = useCallback(async (imageData: string): Promise<string | null> => {
    if (!isInitialized) {
      setError('Face recognition not initialized');
      return null;
    }

    try {
      setIsLoading(true);
      setError(null);
      const userId = await localFaceRecognition.authenticateFaceLocally(imageData);
      return userId;
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Authentication failed');
      return null;
    } finally {
      setIsLoading(false);
    }
  }, [isInitialized]);

  // Check if user has registered face
  const checkFaceRegistration = useCallback(async (userId: string): Promise<boolean> => {
    if (!isInitialized) return false;

    try {
      return await localFaceRecognition.isFaceRegistered(userId);
    } catch (err) {
      console.error('Failed to check face registration:', err);
      return false;
    }
  }, [isInitialized]);

  // Get stored faces count
  const getStoredFacesCount = useCallback(async (): Promise<number> => {
    if (!isInitialized) return 0;

    try {
      return await localFaceRecognition.getStoredFacesCount();
    } catch (err) {
      console.error('Failed to get stored faces count:', err);
      return 0;
    }
  }, [isInitialized]);

  // Clear all local face data
  const clearLocalData = useCallback(async (): Promise<void> => {
    try {
      await localFaceRecognition.clearLocalData();
    } catch (err) {
      console.error('Failed to clear local data:', err);
    }
  }, []);

  // Export face data for backup
  const exportFaceData = useCallback(async (): Promise<string | null> => {
    try {
      return await localFaceRecognition.exportLocalData();
    } catch (err) {
      console.error('Failed to export face data:', err);
      return null;
    }
  }, []);

  // Import face data from backup
  const importFaceData = useCallback(async (data: string): Promise<boolean> => {
    try {
      await localFaceRecognition.importLocalData(data);
      return true;
    } catch (err) {
      console.error('Failed to import face data:', err);
      return false;
    }
  }, []);

  return {
    isInitialized,
    isLoading,
    error,
    registerFace,
    authenticateFace,
    checkFaceRegistration,
    getStoredFacesCount,
    clearLocalData,
    exportFaceData,
    importFaceData
  };
};