export class Laplacian {
  compute(imageData: ImageData): number {
    const { data, width, height } = imageData;
    // Use 3x3 Laplacian kernel: [0,-1,0; -1,4,-1; 0,-1,0]
    let sumVar = 0;
    const laplacianValues: number[] = [];

    for (let y = 1; y < height - 1; y++) {
      for (let x = 1; x < width - 1; x++) {
        const idx = (y * width + x) * 4;
        const g = (data[idx] + data[idx + 1] + data[idx + 2]) / 3; // grayscale

        const neighbors = [
          this.getGray(data, width, x - 1, y),
          this.getGray(data, width, x + 1, y),
          this.getGray(data, width, x, y - 1),
          this.getGray(data, width, x, y + 1),
        ];
        const lap = neighbors[0] + neighbors[1] + neighbors[2] + neighbors[3] - 4 * g;
        laplacianValues.push(lap);
      }
    }

    const mean = laplacianValues.reduce((a, b) => a + b, 0) / laplacianValues.length;
    const variance = laplacianValues.reduce((acc, val) => acc + (val - mean) ** 2, 0) / laplacianValues.length;
    return variance;
  }

  private getGray(data: Uint8ClampedArray, width: number, x: number, y: number): number {
    const idx = (y * width + x) * 4;
    return (data[idx] + data[idx + 1] + data[idx + 2]) / 3;
  }
}
