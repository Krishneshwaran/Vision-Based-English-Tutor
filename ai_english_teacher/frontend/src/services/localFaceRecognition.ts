import * as faceapi from 'face-api.js';
import { localFaceStorage } from './localFaceStorage';

class LocalFaceRecognition {
  private modelsLoaded = false;

  async loadModels(): Promise<void> {
    if (this.modelsLoaded) return;

    try {
      // Load face-api.js models from CDN
      await Promise.all([
        faceapi.nets.tinyFaceDetector.loadFromUri('/models'),
        faceapi.nets.faceLandmark68Net.loadFromUri('/models'),
        faceapi.nets.faceRecognitionNet.loadFromUri('/models')
      ]);

      this.modelsLoaded = true;
      console.log('Face recognition models loaded successfully');
    } catch (error) {
      console.error('Failed to load face recognition models:', error);
      throw error;
    }
  }

  async detectFace(imageElement: HTMLImageElement | HTMLVideoElement): Promise<faceapi.FaceDetection | null> {
    if (!this.modelsLoaded) {
      await this.loadModels();
    }

    const detection = await faceapi
      .detectSingleFace(imageElement, new faceapi.TinyFaceDetectorOptions())
      .withFaceLandmarks()
      .withFaceDescriptor();

    return detection || null;
  }

  async extractFaceDescriptor(imageData: string): Promise<Float32Array | null> {
    if (!this.modelsLoaded) {
      await this.loadModels();
    }

    // Create image element from base64 data
    const img = new Image();
    img.src = imageData;

    return new Promise((resolve) => {
      img.onload = async () => {
        try {
          const detection = await this.detectFace(img);
          if (detection && detection.descriptor) {
            resolve(new Float32Array(detection.descriptor));
          } else {
            resolve(null);
          }
        } catch (error) {
          console.error('Face descriptor extraction failed:', error);
          resolve(null);
        }
      };

      img.onerror = () => {
        console.error('Failed to load image for face detection');
        resolve(null);
      };
    });
  }

  async registerFaceLocally(
    userId: string,
    userEmail: string,
    userName: string,
    imageData: string
  ): Promise<boolean> {
    try {
      const faceDescriptor = await this.extractFaceDescriptor(imageData);
      if (!faceDescriptor) {
        throw new Error('No face detected in image');
      }

      // Store face data locally
      await localFaceStorage.storeFaceData(userId, faceDescriptor, imageData);

      // Store user data locally
      await localFaceStorage.storeUserData({
        id: userId,
        email: userEmail,
        name: userName,
        faceRegistered: true,
        lastLogin: new Date()
      });

      return true;
    } catch (error) {
      console.error('Local face registration failed:', error);
      return false;
    }
  }

  async authenticateFaceLocally(imageData: string): Promise<string | null> {
    try {
      const faceDescriptor = await this.extractFaceDescriptor(imageData);
      if (!faceDescriptor) {
        return null;
      }

      // Get all stored faces
      const allFaces = await localFaceStorage.getAllFaces();

      let bestMatch = null;
      let bestDistance = Infinity;

      for (const face of allFaces) {
        const distance = faceapi.euclideanDistance(faceDescriptor, face.faceDescriptor);
        if (distance < bestDistance && distance < 0.6) { // Threshold for match
          bestDistance = distance;
          bestMatch = face.userId;
        }
      }

      return bestMatch;
    } catch (error) {
      console.error('Local face authentication failed:', error);
      return null;
    }
  }

  async isFaceRegistered(userId: string): Promise<boolean> {
    try {
      const faces = await localFaceStorage.getFaceData(userId);
      return faces.length > 0;
    } catch (error) {
      console.error('Failed to check face registration:', error);
      return false;
    }
  }

  async getStoredFacesCount(): Promise<number> {
    try {
      const allFaces = await localFaceStorage.getAllFaces();
      return allFaces.length;
    } catch (error) {
      return 0;
    }
  }

  async clearLocalData(): Promise<void> {
    await localFaceStorage.clearAllData();
  }

  async exportLocalData(): Promise<string> {
    return await localFaceStorage.exportData();
  }

  async importLocalData(data: string): Promise<void> {
    await localFaceStorage.importData(data);
  }
}

export const localFaceRecognition = new LocalFaceRecognition();