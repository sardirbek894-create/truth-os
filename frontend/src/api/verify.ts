import { apiClient } from './client';

export interface VerifyPayload {
  did: string;
  proof: string;
  public_key: string;
  signed_payload: string;
  nonce: string;
  sanity_flag: string;
  jitter_val: number;
  elapsed_sec: number;
  session_secret: string;
  delay1: number;
  delay2: number;
}

export async function verify(payload: VerifyPayload) {
  const response = await apiClient.post('/verify', payload);
  return response.data as { verified: boolean; zone: number };
}
