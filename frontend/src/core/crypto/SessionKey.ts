export class SessionKey {
  private keyPair: CryptoKeyPair | null = null;
  private nonceCounter: number = 0;

  async generate(): Promise<void> {
    this.keyPair = await crypto.subtle.generateKey(
      {
        name: 'Ed25519',
      },
      true, // extractable
      ['sign', 'verify']
    ) as CryptoKeyPair;
    this.nonceCounter = 0;
  }

  async sign(payload: Uint8Array): Promise<Uint8Array> {
    if (!this.keyPair || !this.keyPair.privateKey) throw new Error('Key not generated');
    const signature = await crypto.subtle.sign(
      'Ed25519',
      this.keyPair.privateKey,
      payload
    );
    return new Uint8Array(signature);
  }

  getPublicKey(): CryptoKey {
    if (!this.keyPair) throw new Error('Key not generated');
    return this.keyPair.publicKey;
  }

  async getPublicKeyBase64(): Promise<string> {
    const pub = this.getPublicKey();
    const exported = await crypto.subtle.exportKey('spki', pub);
    const binary = String.fromCharCode(...new Uint8Array(exported));
    return btoa(binary);
  }

  getNextNonce(): string {
    // Batch nonce: 1 per second, but we increment counter and combine with timestamp
    const timestamp = Math.floor(Date.now() / 1000).toString();
    const counterStr = (++this.nonceCounter).toString().padStart(10, '0');
    return `${timestamp}-${counterStr}`;
  }
}
