export class CameraWorker {
  private worker: Worker | null = null;
  private pendingFrames: number = 0;
  private readonly MAX_PENDING = 2;

  constructor() {
    this.worker = new Worker(new URL('../../workers/camera.worker.ts', import.meta.url), {
      type: 'module',
    });
  }

  async processFrame(bitmap: ImageBitmap): Promise<ImageData> {
    if (!this.worker) throw new Error('Worker not initialized');

    if (this.pendingFrames >= this.MAX_PENDING) {
      // Drop frame if worker is busy
      bitmap.close();
      throw new Error('Worker busy, frame dropped');
    }

    this.pendingFrames++;

    return new Promise((resolve, reject) => {
      const handler = (e: MessageEvent) => {
        if (e.data.imageData) {
          this.pendingFrames--;
          this.worker!.removeEventListener('message', handler);
          resolve(e.data.imageData);
        }
      };

      this.worker!.addEventListener('message', handler);
      this.worker!.postMessage({ type: 'frame', bitmap }, [bitmap]);

      // Timeout after 100ms
      setTimeout(() => {
        this.pendingFrames--;
        this.worker!.removeEventListener('message', handler);
        reject(new Error('Frame processing timeout'));
      }, 100);
    });
  }

  terminate(): void {
    this.worker?.terminate();
    this.worker = null;
  }
}
