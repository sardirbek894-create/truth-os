import { Landmark } from '../face/FaceMesh';

export interface SanityResult {
  status: 'PASS' | 'FAIL';
  centroid: { x: number; y: number };
  reason?: string;
}

export class SanityFlag {
  private readonly MIN: number = 0.2;
  private readonly MAX: number = 0.8;

  check(landmarks: Landmark[]): SanityResult {
    if (landmarks.length === 0) {
      return { status: 'FAIL', centroid: { x: 0, y: 0 }, reason: 'No landmarks provided' };
    }

    let sumX = 0, sumY = 0;
    for (const lm of landmarks) {
      sumX += lm.x;
      sumY += lm.y;
    }
    const centroid = {
      x: sumX / landmarks.length,
      y: sumY / landmarks.length,
    };

    if (centroid.x < this.MIN || centroid.x > this.MAX || centroid.y < this.MIN || centroid.y > this.MAX) {
      return {
        status: 'FAIL',
        centroid,
        reason: `Centroid out of safe zone: (${centroid.x.toFixed(3)}, ${centroid.y.toFixed(3)})`,
      };
    }

    return { status: 'PASS', centroid };
  }
}
