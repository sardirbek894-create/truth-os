import { useEffect, useRef, useState, useCallback } from 'react';
import { CameraManager, CameraConfig } from '../core/camera/CameraManager';

export function useCamera(config: Partial<CameraConfig> = {}) {
  const managerRef = useRef<CameraManager | null>(null);
  const [isActive, setIsActive] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const videoRef = useRef<HTMLVideoElement>(null!);

  useEffect(() => {
    managerRef.current = new CameraManager({
      width: 640,
      height: 480,
      fps: 30,
      facingMode: 'user',
      ...config,
    });
    return () => {
      managerRef.current?.stop();
    };
  }, []);

  const start = useCallback(async () => {
    try {
      if (!managerRef.current) return;
      await managerRef.current.init();
      // Hijack video element
      const video = managerRef.current.getVideoElement();
      videoRef.current = video;
      setIsActive(true);
      setError(null);
    } catch (err: any) {
      setError(err.message || 'Failed to start camera');
    }
  }, []);

  const stop = useCallback(() => {
    managerRef.current?.stop();
    setIsActive(false);
  }, []);

  const getWorker = useCallback(() => {
    return managerRef.current?.getWorker() ?? null;
  }, []);

  return { videoRef, isActive, error, start, stop, getWorker };
}
