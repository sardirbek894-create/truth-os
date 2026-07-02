import { LBP } from '../core/texture/LBP';
import { Laplacian } from '../core/texture/Laplacian';

self.onmessage = (e: MessageEvent) => {
  const { imageData } = e.data;
  if (!imageData) return;

  const lbp = new LBP();
  const histogram = lbp.compute(imageData);

  const laplacian = new Laplacian();
  const variance = laplacian.compute(imageData);

  // Brightness: average gray level
  const { data } = imageData;
  let totalGray = 0;
  const pixels = imageData.width * imageData.height;
  for (let i = 0; i < data.length; i += 4) {
    totalGray += (data[i] + data[i + 1] + data[i + 2]) / 3;
  }
  const brightness = totalGray / pixels;

  self.postMessage({ lbpHist: histogram, laplacianVar: variance, brightness });
};
