import { create } from 'zustand';
import type { Landmark } from '../core/face/FaceMesh';
import type { ScanResult } from '../hooks/useBiometricScan';

interface ScanState {
  status: 'idle' | 'scanning' | 'processing' | 'success' | 'failure' | 'manual_review';
  progress: number;
  currentStep: number;
  landmarks: Landmark[];
  deepfakeScore: number | null;
  result: ScanResult | null;
  error: string | null;
  setStatus: (status: ScanState['status']) => void;
  setProgress: (progress: number) => void;
  setCurrentStep: (step: number) => void;
  setLandmarks: (landmarks: Landmark[]) => void;
  setDeepfakeScore: (score: number) => void;
  setResult: (result: ScanResult) => void;
  setError: (error: string) => void;
  reset: () => void;
}

export const useScanStore = create<ScanState>((set) => ({
  status: 'idle',
  progress: 0,
  currentStep: 0,
  landmarks: [],
  deepfakeScore: null,
  result: null,
  error: null,
  setStatus: (status) => set({ status }),
  setProgress: (progress) => set({ progress }),
  setCurrentStep: (step) => set({ currentStep: step }),
  setLandmarks: (landmarks) => set({ landmarks }),
  setDeepfakeScore: (score) => set({ deepfakeScore: score }),
  setResult: (result) => set({ result }),
  setError: (error) => set({ error }),
  reset: () =>
    set({
      status: 'idle',
      progress: 0,
      currentStep: 0,
      landmarks: [],
      deepfakeScore: null,
      result: null,
      error: null,
    }),
}));
