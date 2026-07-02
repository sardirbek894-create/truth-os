import { Landmark } from '../face/FaceMesh';

export interface RoiData {
  s1: Float32Array; // peshona
  s2: Float32Array; // chap yonoq
  s3: Float32Array; // o‘ng yonoq
}

export class RoiExtractor {
  extract(landmarks: Landmark[], imageData: ImageData): RoiData {
    if (landmarks.length < 455) throw new Error('Not enough landmarks');
    // Landmark indices: 10 (forehead), 234 (left cheek), 454 (right cheek)
    const forehead = landmarks[10];
    const leftCheek = landmarks[234];
    const rightCheek = landmarks[454];

    const s1 = this.getROI(imageData, forehead, 10);
    const s2 = this.getROI(imageData, leftCheek, 10);
    const s3 = this.getROI(imageData, rightCheek, 10);

    return { s1, s2, s3 };
  }

  private getROI(imageData: ImageData, center: Landmark, size: number): Float32Array {
    const { data, width, height } = imageData;
    const cx = Math.round(center.x * width);
    const cy = Math.round(center.y * height);
    const half = Math.floor(size / 2);
    const values: number[] = [];

    for (let y = cy - half; y <= cy + half; y++) {
      for (let x = cx - half; x <= cx + half; x++) {
        if (x >= 0 && x < width && y >= 0 && y < height) {
          const idx = (y * width + x) * 4;
          // Average green channel
          values.push(data[idx + 1]); // green
        }
      }
    }
    return Float32Array.from(values);
  }
}
