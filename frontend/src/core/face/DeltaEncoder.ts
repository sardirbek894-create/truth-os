import { Landmark } from './FaceMesh';

export interface FrameData {
  type: 'ABS' | 'DELTA';
  data: number[];
  frameIndex: number;
  faceDetected: boolean;
}

export class DeltaEncoder {
  private previousFrame: number[] | null = null;
  private isFirstFrame: boolean = true;
  private frameCounter: number = 0;
  private readonly ABSOLUTE_SIZE: number = 32; // 16 landmarks * 2 (x,y)

  encode(landmarks: Landmark[], faceDetected: boolean): FrameData {
    this.frameCounter++;

    // Rule: If no face detected, send drop flag (999999) and reset previous frame
    if (!faceDetected) {
      this.previousFrame = null; // force next frame to be ABS
      return {
        type: 'ABS',
        data: Array(this.ABSOLUTE_SIZE).fill(999999),
        frameIndex: this.frameCounter - 1,
        faceDetected: false,
      };
    }

    // Flatten landmarks into [x0,y0,x1,y1,...]
    const currentFlat: number[] = [];
    for (const lm of landmarks) {
      currentFlat.push(lm.x, lm.y);
    }
    // Pad to exactly 32 floats if less (should be 32)
    while (currentFlat.length < this.ABSOLUTE_SIZE) {
      currentFlat.push(0);
    }

    // Rule 1: First frame -> ABS
    if (this.isFirstFrame) {
      this.isFirstFrame = false;
      this.previousFrame = currentFlat;
      return {
        type: 'ABS',
        data: currentFlat,
        frameIndex: this.frameCounter - 1,
        faceDetected: true,
      };
    }

    // Rule 2: Previous frame was a face-drop (previousFrame is null) -> ABS
    if (this.previousFrame === null) {
      this.previousFrame = currentFlat;
      return {
        type: 'ABS',
        data: currentFlat,
        frameIndex: this.frameCounter - 1,
        faceDetected: true,
      };
    }

    // Compute delta
    const delta: number[] = [];
    for (let i = 0; i < this.ABSOLUTE_SIZE; i++) {
      delta.push(currentFlat[i] - this.previousFrame[i]);
    }
    const deltaSize = delta.reduce((acc, val) => acc + Math.abs(val), 0);

    // Rule 3: If delta size > absolute size (sum of abs values) -> ABS (compression fail)
    const absSize = currentFlat.reduce((acc, val) => acc + Math.abs(val), 0);
    if (deltaSize > absSize) {
      this.previousFrame = currentFlat;
      return {
        type: 'ABS',
        data: currentFlat,
        frameIndex: this.frameCounter - 1,
        faceDetected: true,
      };
    }

    // Otherwise, send DELTA
    this.previousFrame = currentFlat;
    return {
      type: 'DELTA',
      data: delta,
      frameIndex: this.frameCounter - 1,
      faceDetected: true,
    };
  }

  reset(): void {
    this.previousFrame = null;
    this.isFirstFrame = true;
    this.frameCounter = 0;
  }
}
