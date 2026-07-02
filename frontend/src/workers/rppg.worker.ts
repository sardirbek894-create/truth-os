import { ParabolicInterpolator } from '../core/rppg/ParabolicInterpolator';

self.onmessage = (e: MessageEvent) => {
  const { s1Frames, s2Frames, s3Frames, frameMs } = e.data;
  // Compute cross-correlation between S1 and S2, and S2 and S3
  const delay1 = computeDelay(s1Frames, s2Frames, frameMs);
  const delay2 = computeDelay(s2Frames, s3Frames, frameMs);
  self.postMessage({ delay1, delay2 });
};

function computeDelay(sigA: Float32Array[], sigB: Float32Array[], frameMs: number): number {
  // Flatten signals (average of ROI per frame)
  const a = sigA.map((roi) => roi.reduce((s, v) => s + v, 0) / roi.length);
  const b = sigB.map((roi) => roi.reduce((s, v) => s + v, 0) / roi.length);
  const N = a.length;

  // Cross-correlation for lags from 0 to N-1
  const ccf = new Float32Array(N);
  for (let lag = 0; lag < N; lag++) {
    let sum = 0;
    for (let t = 0; t < N - lag; t++) {
      sum += a[t] * b[t + lag];
    }
    ccf[lag] = sum;
  }

  // Find peak index
  let peakIndex = 0;
  let maxVal = ccf[0];
  for (let i = 1; i < N; i++) {
    if (ccf[i] > maxVal) {
      maxVal = ccf[i];
      peakIndex = i;
    }
  }

  // Parabolic interpolation (circular buffer safe)
  const interpolator = new ParabolicInterpolator();
  return interpolator.interpolate(ccf, peakIndex, frameMs);
}
