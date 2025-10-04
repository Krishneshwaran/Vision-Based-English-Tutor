import React, { useState } from 'react';
import { FaceCapture } from './FaceCapture';
import { useLocalFaceAuth } from '../hooks/useLocalFaceAuth';
import { HardDrive, Cloud, Download, Upload } from 'lucide-react';

interface LocalFaceAuthDemoProps {
  userId: string;
  userEmail: string;
  userName: string;
  onAuthenticated: (userId: string) => void;
}

export const LocalFaceAuthDemo: React.FC<LocalFaceAuthDemoProps> = ({
  userId,
  userEmail,
  userName,
  onAuthenticated
}) => {
  const {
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
  } = useLocalFaceAuth();

  const [mode, setMode] = useState<'register' | 'login'>('register');
  const [storageMode, setStorageMode] = useState<'local' | 'cloud'>('local');
  const [facesCount, setFacesCount] = useState(0);
  const [isRegistered, setIsRegistered] = useState(false);

  React.useEffect(() => {
    if (isInitialized) {
      checkFaceRegistration(userId).then(setIsRegistered);
      getStoredFacesCount().then(setFacesCount);
    }
  }, [isInitialized, userId, checkFaceRegistration, getStoredFacesCount]);

  const handleFaceCapture = async (imageData: string) => {
    if (storageMode === 'local') {
      if (mode === 'register') {
        const success = await registerFace(userId, userEmail, userName, imageData);
        if (success) {
          setIsRegistered(true);
          setFacesCount(prev => prev + 1);
          alert('Face registered locally! You can now login with face recognition.');
        } else {
          alert('Face registration failed. Please try again.');
        }
      } else {
        const authenticatedUserId = await authenticateFace(imageData);
        if (authenticatedUserId === userId) {
          onAuthenticated(userId);
          alert('Face authentication successful!');
        } else {
          alert('Face not recognized. Please try again.');
        }
      }
    } else {
      // Handle cloud/server registration/login
      alert('Cloud mode not implemented in this demo. Switch to Local mode.');
    }
  };

  const handleExportData = async () => {
    const data = await exportFaceData();
    if (data) {
      // Create download link
      const blob = new Blob([data], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = 'face_backup.json';
      a.click();
      URL.revokeObjectURL(url);
    }
  };

  const handleImportData = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      const reader = new FileReader();
      reader.onload = async (e) => {
        const data = e.target?.result as string;
        const success = await importFaceData(data);
        if (success) {
          alert('Face data imported successfully!');
          // Refresh counts
          setIsRegistered(await checkFaceRegistration(userId));
          setFacesCount(await getStoredFacesCount());
        } else {
          alert('Failed to import face data.');
        }
      };
      reader.readAsText(file);
    }
  };

  const handleClearData = async () => {
    if (confirm('Are you sure you want to clear all local face data? This cannot be undone.')) {
      await clearLocalData();
      setIsRegistered(false);
      setFacesCount(0);
      alert('Local face data cleared.');
    }
  };

  if (!isInitialized) {
    return (
      <div className="flex items-center justify-center p-8">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto mb-4"></div>
          <p className="text-gray-600">Initializing face recognition...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-md mx-auto p-6 space-y-6">
      <div className="text-center">
        <h2 className="text-2xl font-bold text-gray-800 mb-2">Local Face Authentication</h2>
        <p className="text-gray-600">Face data stored locally on your device</p>
      </div>

      {/* Storage Mode Toggle */}
      <div className="bg-blue-50 border border-blue-200 rounded-lg p-4">
        <div className="flex items-center justify-between mb-2">
          <span className="text-sm font-medium text-gray-700">Storage Mode:</span>
          <div className="flex space-x-2">
            <button
              onClick={() => setStorageMode('cloud')}
              className={`flex items-center px-3 py-1 rounded-md text-sm ${
                storageMode === 'cloud'
                  ? 'bg-blue-100 text-blue-700 border border-blue-300'
                  : 'bg-gray-100 text-gray-600 border border-gray-300'
              }`}
            >
              <Cloud className="w-4 h-4 mr-1" />
              Cloud
            </button>
            <button
              onClick={() => setStorageMode('local')}
              className={`flex items-center px-3 py-1 rounded-md text-sm ${
                storageMode === 'local'
                  ? 'bg-green-100 text-green-700 border border-green-300'
                  : 'bg-gray-100 text-gray-600 border border-gray-300'
              }`}
            >
              <HardDrive className="w-4 h-4 mr-1" />
              Local ({facesCount})
            </button>
          </div>
        </div>
        <p className="text-xs text-gray-600">
          {storageMode === 'local'
            ? 'Face data stored locally (works offline, persists across sessions)'
            : 'Face data stored on server (requires internet)'
          }
        </p>
      </div>

      {/* Mode Toggle */}
      <div className="flex space-x-2">
        <button
          onClick={() => setMode('register')}
          className={`flex-1 py-2 px-4 rounded-md text-sm font-medium ${
            mode === 'register'
              ? 'bg-blue-600 text-white'
              : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
          }`}
        >
          Register Face
        </button>
        <button
          onClick={() => setMode('login')}
          disabled={!isRegistered}
          className={`flex-1 py-2 px-4 rounded-md text-sm font-medium ${
            mode === 'login'
              ? 'bg-green-600 text-white'
              : 'bg-gray-200 text-gray-700 hover:bg-gray-300 disabled:opacity-50'
          }`}
        >
          Login with Face
        </button>
      </div>

      {/* Face Capture Component */}
      <FaceCapture
        onCapture={handleFaceCapture}
        onError={(error) => alert(`Error: ${error}`)}
        title={mode === 'register' ? "Register Your Face" : "Login with Face"}
        description={
          mode === 'register'
            ? "Capture your face to register locally on this device"
            : "Look at the camera to authenticate with your registered face"
        }
      />

      {/* Management Buttons */}
      {storageMode === 'local' && (
        <div className="space-y-2">
          <div className="flex space-x-2">
            <button
              onClick={handleExportData}
              className="flex-1 flex items-center justify-center px-4 py-2 bg-purple-600 text-white rounded-md hover:bg-purple-700 text-sm"
            >
              <Download className="w-4 h-4 mr-2" />
              Export Data
            </button>
            <label className="flex-1 flex items-center justify-center px-4 py-2 bg-orange-600 text-white rounded-md hover:bg-orange-700 cursor-pointer text-sm">
              <Upload className="w-4 h-4 mr-2" />
              Import Data
              <input
                type="file"
                accept=".json"
                onChange={handleImportData}
                className="hidden"
              />
            </label>
          </div>
          <button
            onClick={handleClearData}
            className="w-full px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 text-sm"
          >
            Clear All Local Data
          </button>
        </div>
      )}

      {error && (
        <div className="p-3 bg-red-100 border border-red-400 text-red-700 rounded-md">
          {error}
        </div>
      )}

      {isLoading && (
        <div className="text-center text-gray-600">
          Processing...
        </div>
      )}
    </div>
  );
};