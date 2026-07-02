export interface Landmark {
  x: number;  // 0.0-1.0 normalized
  y: number;  // 0.0-1.0 normalized
  z?: number; // ⚠️ NOT USED! Faqat x,y ishlatiladi (TRAP #3)
}

// @ts-ignore – MediaPipe types are available from CDN
import { FaceMesh as MediaPipeFaceMesh, Results } from '@mediapipe/face_mesh';

export class FaceMesh {
  private faceMesh: MediaPipeFaceMesh | null = null;
  private loaded: boolean = false;
  private latestResults: Landmark[] = [];

  private readonly KEY_LANDMARKS = [1, 33, 133, 159, 158, 153, 362, 263, 387, 386, 385, 380, 10, 152, 234, 454];

  async load(): Promise<void> {
    this.faceMesh = new MediaPipeFaceMesh({
      locateFile: (file: string) => `https://cdn.jsdelivr.net/npm/@mediapipe/face_mesh/${file}`,
    });

    await this.faceMesh.initialize();
    this.loaded = true;
  }

  async detect(input: HTMLVideoElement | ImageData): Promise<Landmark[]> {
    if (!this.faceMesh || !this.loaded) throw new Error('FaceMesh not loaded');

    const results: Results = await this.faceMesh.send({ image: input as HTMLVideoElement }); // works for both

    if (results.multiFaceLandmarks && results.multiFaceLandmarks.length > 0) {
      const fullLandmarks = results.multiFaceLandmarks[0];
      // Extract only the 16 key landmarks and only x,y
      const keyLandmarks: Landmark[] = this.KEY_LANDMARKS.map((idx) => ({
        x: fullLandmarks[idx].x,
        y: fullLandmarks[idx].y,
        // z deliberately omitted (TRAP #3)
      }));
      this.latestResults = keyLandmarks;
      return keyLandmarks;
    }
    return [];
  }

  getLandmarks(): Landmark[] {
    return this.latestResults;
  }

  isLoaded(): boolean {
    return this.loaded;
  }
}
