import React, { useEffect, useRef, useState } from 'react';
import type { Landmark } from '../core/face/FaceMesh';

interface FaceMeshVisualizerProps {
  landmarks: Landmark[];
  videoRef: React.RefObject<HTMLVideoElement>;
  width?: number;
  height?: number;
  showFps?: boolean;
}

export const FaceMeshVisualizer: React.FC<FaceMeshVisualizerProps> = ({
  landmarks,
  videoRef,
  width = 640,
  height = 480,
  showFps = false,
}) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const fpsRef = useRef<number>(0);
  const lastTimeRef = useRef<number>(0);
  const [fps, setFps] = useState<number>(0);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    // FPS calculation
    const now = performance.now();
    if (lastTimeRef.current) {
      const delta = now - lastTimeRef.current;
      fpsRef.current = Math.round(1000 / delta);
    }
    lastTimeRef.current = now;
    if (showFps) setFps(fpsRef.current);

    ctx.clearRect(0, 0, width, height);

    if (landmarks.length === 0) return;

    const video = videoRef.current;
    if (!video || video.readyState < 2) return;

    const vw = video.videoWidth;
    const vh = video.videoHeight;

    // Map landmarks to canvas coordinates
    const points = landmarks.map(lm => ({
      x: lm.x * width,
      y: lm.y * height,
    }));

    // Draw connections (simple mesh edges)
    ctx.beginPath();
    ctx.strokeStyle = 'rgba(0, 255, 100, 0.5)';
    ctx.lineWidth = 1;
    for (let i = 0; i < points.length - 1; i++) {
      ctx.moveTo(points[i].x, points[i].y);
      ctx.lineTo(points[i + 1].x, points[i + 1].y);
    }
    ctx.stroke();

    // Draw landmarks
    const eyeIndices = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]; // Simplified eye region
    points.forEach((p, i) => {
      ctx.beginPath();
      if (eyeIndices.includes(i)) {
        ctx.fillStyle = 'red';
      } else {
        ctx.fillStyle = 'green';
      }
      ctx.arc(p.x, p.y, 3, 0, 2 * Math.PI);
      ctx.fill();
    });

    if (showFps) {
      ctx.font = '16px monospace';
      ctx.fillStyle = 'white';
      ctx.fillText(`${fps} FPS`, width - 80, 30);
    }
  }, [landmarks, width, height, showFps, videoRef]);

  return (
    <canvas
      ref={canvasRef}
      width={width}
      height={height}
      className="absolute inset-0 z-10 pointer-events-none"
    />
  );
};
