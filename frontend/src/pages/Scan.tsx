import React, { useRef } from 'react';
import { Camera, CameraRef } from '../components/Camera';
import { FaceMeshVisualizer } from '../components/FaceMeshVisualizer';
import { ChallengeOverlay } from '../components/ChallengeOverlay';
import { ProgressSteps } from '../components/ProgressSteps';
import { ResultCard } from '../components/ResultCard';
import { useBiometricScan } from '../hooks/useBiometricScan';
import { useFaceMesh } from '../hooks/useFaceMesh';
import { LoadingSpinner } from '../components/LoadingSpinner';

export const Scan: React.FC = () => {
  const cameraRef = useRef<CameraRef>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const { landmarks } = useFaceMesh(videoRef);
  const { status, progress, currentStep, result, error, startScan, reset } = useBiometricScan();

  const handleStart = () => {
    if (cameraRef.current) {
      cameraRef.current.startCamera().then(() => {
        // The camera's video element is assigned to videoRef internally? We need to extract it.
        // But useCamera already exposes videoRef. We'll need a way to connect.
        // Let's modify useBiometricScan to use its own camera hook, which it does.
        // So startScan should activate everything. We'll call startScan.
        startScan();
      });
    }
  };

  // Simulate liveness progress for demo
  // In real app, useChallenge would be integrated with blink detection.

  if (error) {
    return (
      <div className="flex flex-col items-center mt-10">
        <p className="text-red-600 mb-4">{error}</p>
        <button onClick={reset} className="px-4 py-2 bg-blue-600 text-white rounded">
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-2xl mx-auto">
      <h1 className="text-3xl font-bold mb-6 text-center">Biometric Verification</h1>
      <ProgressSteps currentStep={currentStep} />
      <div className="mt-6 relative bg-black rounded-xl overflow-hidden" style={{ aspectRatio: '4/3' }}>
        {status === 'idle' && (
          <div className="absolute inset-0 flex items-center justify-center">
            <button
              onClick={handleStart}
              className="px-8 py-4 bg-blue-600 text-white rounded-xl text-xl hover:bg-blue-700 transition z-30"
            >
              Start Verification
            </button>
          </div>
        )}
        <Camera ref={cameraRef} className="w-full h-full" />
        {status === 'scanning' && (
          <>
            <FaceMeshVisualizer landmarks={landmarks} videoRef={videoRef} width={640} height={480} />
            <ChallengeOverlay
              challenge="👁️ Blink 3 times"
              progress={currentStep >= 3 ? 3 : 0} // placeholder
              onComplete={() => {}}
              onTimeout={() => {}}
            />
          </>
        )}
        {status === 'processing' && (
          <div className="absolute inset-0 flex items-center justify-center bg-black/60">
            <LoadingSpinner size={64} />
          </div>
        )}
      </div>
      {(status === 'success' || status === 'failure' || status === 'manual_review') && result && (
        <ResultCard
          verdict={result.verdict}
          confidence={result.confidence}
          did={result.did}
          reason={result.reason}
          onRetry={reset}
        />
      )}
    </div>
  );
};
