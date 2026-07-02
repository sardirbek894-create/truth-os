import { useEffect, useState, useRef, useCallback } from 'react';
import type { Landmark } from '../core/face/FaceMesh';
import { FaceMesh } from '../core/face/FaceMesh';

export function useFaceMesh(videoRef: React.RefObject<HTMLVideoElement>) {
  const [landmarks, setLandmarks] = useState<Landmark[]>([]);
  const [faceDetected, setFaceDetected] = useState(false);
  const [isLoaded, setIsLoaded] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const faceMeshRef = useRef<FaceMesh | null>(null);
  const animFrameRef = useRef<number>(0);

  useEffect(() => {
    const fm = new FaceMesh();
    faceMeshRef.current = fm;
    fm.load()
      .then(() => setIsLoaded(true))
      .catch(e => setError(e.message || 'FaceMesh load failed'));
  }, []);

  useEffect(() => {
    if (!isLoaded || !videoRef.current) return;

    let running = true;
    const detectLoop = async () => {
      if (!running || !faceMeshRef.current) return;
      const video = videoRef.current;
      if (video && video.readyState >= 2) {
        try {
          const result = await faceMeshRef.current.detect(video);
          setLandmarks(result);
          setFaceDetected(result.length > 0);
        } catch (e) {
          // Ignore detection errors per frame
        }
      }
      animFrameRef.current = requestAnimationFrame(detectLoop);
    };
    animFrameRef.current = requestAnimationFrame(detectLoop);

    return () => {
      running = false;
      cancelAnimationFrame(animFrameRef.current);
    };
  }, [isLoaded, videoRef]);

  return { landmarks, faceDetected, isLoaded, error };
}
