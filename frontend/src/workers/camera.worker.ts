let offscreenCanvas: OffscreenCanvas | null = null;
let ctx: OffscreenCanvasRenderingContext2D | null = null;

self.onmessage = async (e: MessageEvent) => {
  const { type, canvas, bitmap } = e.data;

  if (type === 'init') {
    offscreenCanvas = canvas;
    ctx = offscreenCanvas.getContext('2d');
  } else if (type === 'frame') {
    if (!ctx || !offscreenCanvas) return;
    // Draw the VideoFrame or ImageBitmap
    ctx.clearRect(0, 0, offscreenCanvas.width, offscreenCanvas.height);
    ctx.drawImage(bitmap, 0, 0, offscreenCanvas.width, offscreenCanvas.height);
    bitmap.close(); // release

    const imageData = ctx.getImageData(0, 0, offscreenCanvas.width, offscreenCanvas.height);
    // Transfer ownership of the ImageData buffer
    self.postMessage({ imageData }, [imageData.data.buffer]);
  }
};
