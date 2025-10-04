import { openDB, DBSchema, IDBPDatabase } from 'idb';
import * as faceapi from 'face-api.js';

interface FaceData {
  id: string;
  userId: string;
  faceDescriptor: Float32Array;
  faceImage: string; // base64 image
  createdAt: Date;
  label: string;
}

interface FaceStorageDB extends DBSchema {
  faces: {
    key: string;
    value: FaceData;
    indexes: { 'by-user': string };
  };
  users: {
    key: string;
    value: {
      id: string;
      email: string;
      name: string;
      faceRegistered: boolean;
      lastLogin: Date;
    };
  };
}

class LocalFaceStorage {
  private db: IDBPDatabase<FaceStorageDB> | null = null;

  async init(): Promise<void> {
    this.db = await openDB<FaceStorageDB>('FaceAuthDB', 1, {
      upgrade(db) {
        // Faces store
        const faceStore = db.createObjectStore('faces', {
          keyPath: 'id'
        });
        faceStore.createIndex('by-user', 'userId');

        // Users store
        db.createObjectStore('users', {
          keyPath: 'id'
        });
      },
    });
  }

  async storeFaceData(
    userId: string,
    faceDescriptor: Float32Array,
    faceImage: string,
    label: string = 'primary'
  ): Promise<void> {
    if (!this.db) await this.init();

    const faceData: FaceData = {
      id: `${userId}_${Date.now()}`,
      userId,
      faceDescriptor,
      faceImage,
      createdAt: new Date(),
      label
    };

    await this.db!.put('faces', faceData);
  }

  async getFaceData(userId: string): Promise<FaceData[]> {
    if (!this.db) await this.init();

    const faces = await this.db!.getAllFromIndex('faces', 'by-user', userId);
    return faces;
  }

  async storeUserData(userData: {
    id: string;
    email: string;
    name: string;
    faceRegistered: boolean;
    lastLogin: Date;
  }): Promise<void> {
    if (!this.db) await this.init();
    await this.db!.put('users', userData);
  }

  async getUserData(userId: string): Promise<any> {
    if (!this.db) await this.init();
    return await this.db!.get('users', userId);
  }

  async clearAllData(): Promise<void> {
    if (!this.db) await this.init();
    await this.db!.clear('faces');
    await this.db!.clear('users');
  }

  async exportData(): Promise<string> {
    if (!this.db) await this.init();

    const faces = await this.db!.getAll('faces');
    const users = await this.db!.getAll('users');

    return JSON.stringify({ faces, users });
  }

  async getAllFaces(): Promise<FaceData[]> {
    if (!this.db) await this.init();
    return await this.db!.getAll('faces');
  }
}

export const localFaceStorage = new LocalFaceStorage();