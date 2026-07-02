/**
 * Face Mesh Worker — MediaPipe FaceMesh WASM ni worker ichida ishlatadi.
 * UI hech qachon to‘xtamaydi, chunki barcha og‘ir hisoblashlar worker da amalga oshiriladi.
 * 
 * 🔥 KRITIK: Faqat x,y koordinatalar qaytariladi (Z ishlatilmaydi — TRAP #3).
 */

// @ts-ignore — MediaPipe FaceMesh types are loaded from CDN
import { FaceMesh as MediaPipeFaceMesh, Results } from '@mediapipe/face_mesh';

// ===== CONSTANTS =====
// Faqat 16 ta asosiy nuqta (ko‘z, burun, lab, qosh, jag‘)
const KEY_LANDMARKS = [1, 33, 133, 159, 158, 153, 362, 263, 387, 386, 385, 380, 10, 152, 234, 454];
const FACE_MESH_CDN = 'https://cdn.jsdelivr.net/npm/@mediapipe/face_mesh/';

// ===== STATE =====
let faceMesh: MediaPipeFaceMesh | null = null;
let isLoaded = false;
let isProcessing = false;

// ===== MESSAGE HANDLER =====
self.onmessage = async (e: MessageEvent) => {
  const { type, imageData, videoElement } = e.data;

  try {
    switch (type) {
      case 'init':
        await initFaceMesh();
        break;

      case 'detect':
        if (!isLoaded) {
          self.postMessage({ error: 'FaceMesh not loaded yet. Call init first.' });
          return;
        }
        await detectLandmarks(imageData || videoElement);
        break;

      default:
        self.postMessage({ error: `Unknown message type: ${type}` });
    }
  } catch (error: any) {
    self.postMessage({ error: error.message || 'Unknown error' });
  }
};

// ===== INIT FACEMESH =====
async function initFaceMesh(): Promise<void> {
  try {
    faceMesh = new MediaPipeFaceMesh({
      locateFile: (file: string) => `${FACE_MESH_CDN}${file}`,
    });

    // FaceMesh sozlamalari
    faceMesh.setOptions({
      maxNumFaces: 1,
      refineLandmarks: true,
      minDetectionConfidence: 0.7,
      minTrackingConfidence: 0.6,
    });

    // Kutilmagan xatoliklarni ushlab qolish
    faceMesh.onResults((results: Results) => {
      if (isProcessing) {
        self.postMessage({ error: 'Already processing' });
        return;
      }

      isProcessing = true;
      try {
        if (results.multiFaceLandmarks && results.multiFaceLandmarks.length > 0) {
          const full = results.multiFaceLandmarks[0];
          const landmarks = KEY_LANDMARKS.map((idx) => ({
            x: full[idx].x as number, // 0.0-1.0
            y: full[idx].y as number, // 0.0-1.0
            // 🔥 Z ishlatilmaydi! (TRAP #3)
          }));
          self.postMessage({ landmarks, faceDetected: true });
        } else {
          self.postMessage({ landmarks: [], faceDetected: false });
        }
      } catch (error: any) {
        self.postMessage({ error: error.message || 'Detection error' });
      } finally {
        isProcessing = false;
      }
    });

    // Modelni yuklash (WASM)
    await faceMesh.initialize();
    isLoaded = true;
    self.postMessage({ loaded: true });

  } catch (error: any) {
    self.postMessage({ error: `Failed to load FaceMesh: ${error.message}` });
    isLoaded = false;
  }
}

// ===== DETECT LANDMARKS =====
async function detectLandmarks(input: ImageData | HTMLVideoElement): Promise<void> {
  if (!faceMesh || !isLoaded) {
    self.postMessage({ error: 'FaceMesh not loaded' });
    return;
  }

  try {
    await faceMesh.send({ image: input });
    // Natija onResults orqali qaytadi (async)
  } catch (error: any) {
    self.postMessage({ error: error.message || 'Detection failed' });
  }
}
