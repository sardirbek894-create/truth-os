import { useState, useCallback } from 'react';

export function useChallenge() {
  const [challenge, setChallenge] = useState<string | null>(null);
  const [nonce, setNonce] = useState<string | null>(null);
  const [progress, setProgress] = useState(0);
  const [isComplete, setIsComplete] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const startChallenge = useCallback(async (did: string) => {
    try {
      // Simulate backend challenge: blink 3 times
      setChallenge('👁️ Blink 3 times');
      setNonce('challenge-nonce-' + Date.now());
      setProgress(0);
      setIsComplete(false);
    } catch (e: any) {
      setError(e.message);
    }
  }, []);

  const simulateBlink = useCallback(() => {
    if (progress < 3) {
      setProgress(prev => prev + 1);
      if (progress === 2) {
        setIsComplete(true);
        completeChallenge();
      }
    }
  }, [progress]);

  const completeChallenge = useCallback(() => {
    setIsComplete(true);
  }, []);

  const failChallenge = useCallback(() => {
    setError('Challenge failed');
    setIsComplete(false);
  }, []);

  return { challenge, nonce, progress, isComplete, error, startChallenge, completeChallenge, failChallenge, simulateBlink };
}
