import { useRef, useState, useCallback } from 'react';
import { SessionKey } from '../core/crypto/SessionKey';
import { Jitter } from '../core/crypto/Jitter';
import { SanityFlag } from '../core/crypto/SanityFlag';
import type { Landmark } from '../core/face/FaceMesh';
import type { SanityResult } from '../core/crypto/SanityFlag';

export function useCrypto() {
  const sessionKeyRef = useRef<SessionKey>(new SessionKey());
  const jitterRef = useRef<Jitter | null>(null);
  const sanityRef = useRef<SanityFlag>(new SanityFlag());
  const [sessionKey] = useState(sessionKeyRef.current);
  const [jitter] = useState<Jitter | null>(null);

  const generateSessionKey = useCallback(async () => {
    await sessionKeyRef.current.generate();
    // Create Jitter with dummy secret (server should provide)
    jitterRef.current = new Jitter(new Uint8Array(32).fill(1), Date.now());
  }, []);

  const signPayload = useCallback(
    async (payload: Uint8Array) => await sessionKeyRef.current.sign(payload),
    []
  );

  const getPublicKeyBase64 = useCallback(
    async () => await sessionKeyRef.current.getPublicKeyBase64(),
    []
  );

  const getNonce = useCallback(() => sessionKeyRef.current.getNextNonce(), []);

  const checkSanity = useCallback(
    (landmarks: Landmark[]): SanityResult => sanityRef.current.check(landmarks),
    []
  );

  return {
    sessionKey,
    jitter,
    generateSessionKey,
    signPayload,
    getPublicKeyBase64,
    getNonce,
    checkSanity,
  };
}
