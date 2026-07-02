import { useState, useCallback } from 'react';
import { useCamera } from './useCamera';
import { useFaceMesh } from './useFaceMesh';
import { useChallenge } from './useChallenge';
import { useCrypto } from './useCrypto';
import { useApi } from './useApi';
import { useScanStore } from '../store/useScanStore';

export interface ScanResult {
  verdict: 'VERIFIED' | 'REJECTED' | 'MANUAL_REVIEW';
  confidence: number;
  did?: string;
  reason?: string;
}

export function useBiometricScan() {
  const { videoRef, start: startCamera, stop: stopCamera, isActive } = useCamera();
  const { landmarks, faceDetected } = useFaceMesh(videoRef);
  const { challenge, nonce, progress: challengeProgress, startChallenge, completeChallenge, failChallenge } = useChallenge();
  const { sessionKey, generateSessionKey, signPayload, getPublicKeyBase64, getNonce, checkSanity } = useCrypto();
  const { register, getChallenge: getChallengeApi, verify } = useApi();

  const store = useScanStore();

  const [status, setStatus] = useState<'idle' | 'scanning' | 'processing' | 'success' | 'failure' | 'manual_review'>('idle');
  const [progress, setProgress] = useState(0);
  const [currentStep, setCurrentStep] = useState(0);
  const [result, setResult] = useState<ScanResult | null>(null);
  const [error, setError] = useState<string | null>(null);

  const startScan = useCallback(async () => {
    setStatus('scanning');
    setError(null);
    setProgress(0);
    setCurrentStep(0);

    try {
      await startCamera();
      if (!sessionKey) await generateSessionKey();

      // Step 1: Register / get DID
      const publicKey = await getPublicKeyBase64();
      const commitment = 'placeholder_commitment'; // Ideally generate real commitment
      const { did, session_id } = await register(publicKey, commitment);
      store.setResult({ verdict: 'VERIFIED', confidence: 0, did }); // temporary

      setCurrentStep(1);

      // Step 2: Get challenge
      const { nonce: serverNonce, session_id: sid } = await getChallengeApi(did);
      setCurrentStep(2);

      // Step 3: Liveness challenge (blink 3 times)
      await startChallenge(did);
      // Wait for challenge completion (simulate with a loop)
      while (challengeProgress < 3 && status === 'scanning') {
        await new Promise(resolve => setTimeout(resolve, 500));
      }
      completeChallenge();
      setCurrentStep(3);

      // Step 4: Deepfake check (simulated: workers would compute scores)
      // For demo, we'll assume random deepfake score > 0.5
      const deepfakeScore = Math.random();
      store.setDeepfakeScore(deepfakeScore);
      setCurrentStep(4);

      // Step 5: Crypto: sign payload
      const payload = new TextEncoder().encode(`${did}:${serverNonce}:${Date.now()}`);
      const proof = await signPayload(payload);
      const proofB64 = btoa(String.fromCharCode(...proof));
      const jitterVal = Math.floor(Math.random() * 100); // dummy jitter
      const elapsedSec = Math.floor((Date.now() - 0) / 1000);
      const delay1 = 7.5;
      const delay2 = 10.2;
      const sanity = checkSanity(landmarks);
      const sanityFlag = sanity.status === 'PASS' ? 'OK' : 'FAIL';

      setCurrentStep(5);

      // Step 6: Verify API call
      const verifyResult = await verify({
        did,
        proof: proofB64,
        public_key: publicKey,
        signed_payload: btoa(String.fromCharCode(...payload)),
        nonce: serverNonce,
        sanity_flag: sanityFlag,
        jitter_val: jitterVal,
        elapsed_sec: elapsedSec,
        session_secret: btoa('secret32bytes'.repeat(2).slice(0, 32)), // dummy
        delay1,
        delay2,
      });

      if (verifyResult.verified) {
        setStatus('success');
        store.setResult({
          verdict: 'VERIFIED',
          confidence: 95,
          did,
        });
      } else {
        setStatus('failure');
        store.setResult({
          verdict: 'REJECTED',
          confidence: 10,
          reason: 'Verification failed',
        });
      }
    } catch (err: any) {
      setError(err.message || 'Scan failed');
      setStatus('failure');
    }
  }, [startCamera, sessionKey, landmarks, store, challengeProgress, status, generateSessionKey, getPublicKeyBase64, register, getChallengeApi, startChallenge, completeChallenge, signPayload, checkSanity, verify]);

  const reset = useCallback(() => {
    setStatus('idle');
    setProgress(0);
    setCurrentStep(0);
    setResult(null);
    setError(null);
    stopCamera();
  }, [stopCamera]);

  return { status, progress, currentStep, result, error, startScan, reset };
}
