import { apiClient } from './client';

export async function register(publicKey: string, commitment: string) {
  const response = await apiClient.post('/register', {
    public_key: publicKey,
    commitment,
  });
  return response.data as { did: string; session_id: string };
}
