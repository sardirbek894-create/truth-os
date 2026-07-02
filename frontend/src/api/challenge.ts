import { apiClient } from './client';

export async function getChallenge(did: string) {
  const response = await apiClient.get('/challenge', {
    params: { did },
  });
  return response.data as { nonce: string; session_id: string; expires_at: string };
}
