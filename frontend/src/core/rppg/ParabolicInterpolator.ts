export class ParabolicInterpolator {
  /**
   * Parabolic interpolation to refine peak location in circular buffer.
   * @param ccfArray Cross-correlation array (length N)
   * @param peakIndex Integer index of the peak
   * @param frameMs Frame duration in milliseconds
   * @returns Refined peak time in milliseconds
   */
  interpolate(ccfArray: Float32Array, peakIndex: number, frameMs: number): number {
    const N = ccfArray.length;
    // 🔥 TRAP #2: never use -1 index; use circular buffer
    const idxPrev = (peakIndex - 1 + N) % N;
    const idxNext = (peakIndex + 1) % N;

    const y0 = ccfArray[idxPrev];
    const y1 = ccfArray[peakIndex];
    const y2 = ccfArray[idxNext];

    const denom = y0 - 2 * y1 + y2;
    if (Math.abs(denom) < 1e-9) {
      return peakIndex * frameMs; // fallback
    }

    const delta = 0.5 * (y0 - y2) / denom;
    return (peakIndex + delta) * frameMs;
  }
}
