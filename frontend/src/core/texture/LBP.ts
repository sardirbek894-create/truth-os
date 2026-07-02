export class LBP {
  private static readonly WIDTH = 32;
  private static readonly HEIGHT = 32;
  private static readonly BINS = 59; // uniform LBP bins

  compute(imageData: ImageData): Uint8Array {
    const { data, width, height } = imageData;
    // Resize to 32x32 by sampling
    const sampleStepX = width / LBP.WIDTH;
    const sampleStepY = height / LBP.HEIGHT;
    const histogram = new Uint8Array(LBP.BINS).fill(0);

    for (let y = 1; y < LBP.HEIGHT - 1; y++) {
      for (let x = 1; x < LBP.WIDTH - 1; x++) {
        const cx = Math.floor(x * sampleStepX);
        const cy = Math.floor(y * sampleStepY);
        const centerIdx = (cy * width + cx) * 4;
        const centerVal = (data[centerIdx] + data[centerIdx + 1] + data[centerIdx + 2]) / 3;

        // 8 neighbors
        const neighbors = [
          this.getGrayAt(data, width, cx - 1, cy - 1, sampleStepX, sampleStepY),
          this.getGrayAt(data, width, cx, cy - 1, sampleStepX, sampleStepY),
          this.getGrayAt(data, width, cx + 1, cy - 1, sampleStepX, sampleStepY),
          this.getGrayAt(data, width, cx + 1, cy, sampleStepX, sampleStepY),
          this.getGrayAt(data, width, cx + 1, cy + 1, sampleStepX, sampleStepY),
          this.getGrayAt(data, width, cx, cy + 1, sampleStepX, sampleStepY),
          this.getGrayAt(data, width, cx - 1, cy + 1, sampleStepX, sampleStepY),
          this.getGrayAt(data, width, cx - 1, cy, sampleStepX, sampleStepY),
        ];

        let code = 0;
        for (let n = 0; n < 8; n++) {
          if (neighbors[n] >= centerVal) code |= (1 << n);
        }
        // Uniform mapping (simplified: just use code modulo BINS)
        const bin = code % LBP.BINS;
        histogram[bin]++;
      }
    }
    return histogram;
  }

  private static getGrayAt(
    data: Uint8ClampedArray, width: number, x: number, y: number, stepX: number, stepY: number
  ): number {
    // Use actual pixel coords (not sampled)
    const px = Math.min(Math.max(Math.floor(x), 0), width - 1);
    const py = Math.min(Math.max(Math.floor(y), 0), Math.floor(data.length / (4 * width)) - 1);
    const idx = (py * width + px) * 4;
    return (data[idx] + data[idx + 1] + data[idx + 2]) / 3;
  }
}
