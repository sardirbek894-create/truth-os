import axios from 'axios';
import type { AxiosInstance, AxiosError } from 'axios';

const baseURL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

export const apiClient: AxiosInstance = axios.create({
  baseURL,
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config) => {
  config.headers['X-Request-ID'] = crypto.randomUUID?.() ?? Math.random().toString(36).slice(2);
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError) => {
    const originalRequest = error.config as any;
    if (error.response?.status === 429 && !originalRequest._retry) {
      originalRequest._retry = true;
      const retryAfter = error.response.headers['retry-after'] || 1;
      return new Promise((resolve) => setTimeout(resolve, retryAfter * 1000)).then(() => apiClient(originalRequest));
    }
    if (error.response?.status === 503) {
      // Retry with exponential backoff
      originalRequest._retryCount = originalRequest._retryCount || 0;
      if (originalRequest._retryCount < 3) {
        originalRequest._retryCount += 1;
        return new Promise(resolve => setTimeout(resolve, 1000 * 2 ** originalRequest._retryCount)).then(() => apiClient(originalRequest));
      }
    }
    return Promise.reject(error);
  }
);
