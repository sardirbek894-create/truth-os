export interface CameraConfig {
  width: number;
  height: number;
  fps: number;
  facingMode: 'user' | 'environment';
}

export class CameraManager {
  private stream: MediaStream | null = null;
  private video: HTMLVideoElement | null = null;
  private offscreenCanvas: OffscreenCanvas | null = null;
  private worker: Worker | null = null;
  private config: CameraConfig;

  constructor(config: CameraConfig) {
    this.config = config;
    this.video = document.createElement('video');
    this.video.autoplay = true;
    this.video.playsInline = true;
    this.video.muted = true;
  }

  async init(): Promise<void> {
    // Request camera
    this.stream = await navigator.mediaDevices.getUserMedia({
      video: {
        width: { ideal: this.config.width },
        height: { ideal: this.config.height },
        frameRate: { ideal: this.config.fps },
        facingMode: this.config.facingMode,
      },
    });
    this.video!.srcObject = this.stream;

    // Wait for video to be ready
    await new Promise<void>((resolve) => {
      this.video!.onloadedmetadata = () => {
        this.video!.play();
        resolve();
      };
    });

    // Create OffscreenCanvas (will be transferred to worker)
    this.offscreenCanvas = new OffscreenCanvas(this.config.width, this.config.height);

    // Create camera worker
    this.worker = new Worker(new URL('../../workers/camera.worker.ts', import.meta.url), {
      type: 'module',
    });

    // Transfer OffscreenCanvas to worker
    this.worker.postMessage({ type: 'init', canvas: this.offscreenCanvas }, [this.offscreenCanvas]);

    console.log('[CameraManager] Initialized');
  }

  async start(): Promise<void> {
    if (!this.stream || !this.worker) throw new Error('Camera not initialized. Call init() first.');
    // We'll send video frames continuously from the main loop (outside)
    console.log('[CameraManager] Streaming started');
  }

  stop(): void {
    this.stream?.getTracks().forEach((track) => track.stop());
    this.worker?.terminate();
    this.worker = null;
    console.log('[CameraManager] Stopped');
  }

  getVideoElement(): HTMLVideoElement {
    if (!this.video) throw new Error('Camera not initialized');
    return this.video;
  }

  getWorker(): Worker {
    if (!this.worker) throw new Error('Worker not initialized');
    return this.worker;
  }

  isActive(): boolean {
    return this.stream !== null && this.stream.active;
  }
}
