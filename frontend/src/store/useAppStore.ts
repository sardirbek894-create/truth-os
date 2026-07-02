import { create } from 'zustand';

interface AppState {
  did: string | null;
  sessionId: string | null;
  theme: 'light' | 'dark';
  isAuthenticated: boolean;
  setUser: (did: string, sessionId: string) => void;
  logout: () => void;
  setTheme: (theme: 'light' | 'dark') => void;
}

export const useAppStore = create<AppState>((set) => ({
  did: null,
  sessionId: null,
  theme: 'light',
  isAuthenticated: false,
  setUser: (did, sessionId) => set({ did, sessionId, isAuthenticated: true }),
  logout: () => set({ did: null, sessionId: null, isAuthenticated: false }),
  setTheme: (theme) => set({ theme }),
}));
