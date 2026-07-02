import React, { forwardRef, useEffect, useImperativeHandle, useRef, useState } from 'react';

export interface CameraRef {
  video: HTMLVideoElement | null;
  startCamera: () => Promise<void>;
  stopCamera: () => void;
}

interface CameraProps {
  onFrame?: (video: HTMLVideoElement) => void;
  className?: string;
  mirrored?: boolean;
}

export const Camera = forwardRef<CameraRef, CameraProps>(
  ({ onFrame, className = '', mirrored = true }, ref) => {
    const videoRef = useRef<HTMLVideoElement>(null);
    const streamRef = useRef<MediaStream | null>(null);
    const animFrameRef = useRef<number>(0);
    const [isActive, setIsActive] = useState(false);
    const [error, setError] = useState<string | null>(null);

    const startCamera = async () => {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({
          video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' },
        });
        if (videoRef.current) {
          videoRef.current.srcObject = stream;
          streamRef.current = stream;
          await videoRef.current.play();
          setIsActive(true);
        }
      } catch (err: any) {
        setError(err.message || 'Camera access denied');
      }
    };

    const stopCamera = () => {
      streamRef.current?.getTracks().forEach(t => t.stop());
      if (videoRef.current) videoRef.current.srcObject = null;
      streamRef.current = null;
      setIsActive(false);
      cancelAnimationFrame(animFrameRef.current);
    };

    useImperativeHandle(ref, () => ({
      video: videoRef.current,
      startCamera,
      stopCamera,
    }));

    useEffect(() => {
      return () => {
        stopCamera();
      };
    }, []);

    useEffect(() => {
      if (!isActive) return;
      const loop = () => {
        if (videoRef.current && videoRef.current.readyState >= 2) {
          onFrame?.(videoRef.current);
        }
        animFrameRef.current = requestAnimationFrame(loop);
      };
      animFrameRef.current = requestAnimationFrame(loop);
      return () => cancelAnimationFrame(animFrameRef.current);
    }, [isActive, onFrame]);

    return (
      <div className={`relative overflow-hidden bg-black ${className}`}>
        {error && (
          <div className="absolute inset-0 flex items-center justify-center bg-black/60 text-white p-4">
            <p>{error}</p>
            <button onClick={startCamera} className="ml-4 bg-blue-600 px-3 py-1 rounded">
              Retry
            </button>
          </div>
        )}
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          className={`w-full h-full object-cover ${mirrored ? 'transform -scale-x-100' : ''}`}
        />
      </div>
    );
  }
);
