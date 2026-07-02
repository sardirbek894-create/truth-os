export class Jitter {
  private sessionSecret: Uint8Array;
  private serverStartTime: number;

  constructor(sessionSecret: Uint8Array, serverStartTime: number) {
    this.sessionSecret = sessionSecret;
    this.serverStartTime = serverStartTime;
  }

  async generate(value: number, elapsedSec: number): Promise<number> {
    // Step 1: Quantize to integer (no float operations)
    const quantized = Math.round(value * 1000); // safe integer

    // Step 2: Build data string
    const secretHex = Array.from(this.sessionSecret)
      .map((b) => b.toString(16).padStart(2, '0'))
      .join('');
    const data = `${quantized}${elapsedSec}${secretHex}`;

    // Step 3: Hash with SHA-256 (SubtleCrypto)
    const encoder = new TextEncoder();
    const hashBuffer = await crypto.subtle.digest('SHA-256', encoder.encode(data));
    const hashArray = new Uint8Array(hashBuffer);

    // Step 4: jitterBit = LSB of first byte
    const jitterBit = hashArray[0] & 0x01;

    // Step 5: return integer (no float)
    return quantized + jitterBit;
  }
}
