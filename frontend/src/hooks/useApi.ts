import { useCallback } from 'react';
import { apiClient } from '../api/client';
import { register as registerApi } from '../api/register';
import { getChallenge } from '../api/challenge';
import { verify as verifyApi, VerifyPayload } from '../api/verify';

export function useApi() {
  const register = useCallback(async (publicKey: string, commitment: string) => {
    return await registerApi(publicKey, commitment);
  }, []);

  const getChallengeFn = useCallback(async (did: string) => {
    return await getChallenge(did);
  }, []);

  const verify = useCallback(async (payload: VerifyPayload) => {
    return await verifyApi(payload);
  }, []);

  return { register, getChallenge: getChallengeFn, verify };
}
