import React, { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { api, tokenStore } from '../lib/api';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [banker, setBanker] = useState(null);
  const [loading, setLoading] = useState(true);

  // On mount: if we have a token, verify it
  useEffect(() => {
    const tok = tokenStore.get();
    if (!tok) {
      setLoading(false);
      return;
    }
    api('/auth/me')
      .then((b) => setBanker(b))
      .catch(() => {
        tokenStore.clear();
        setBanker(null);
      })
      .finally(() => setLoading(false));
  }, []);

  // Listen for global 401 events from the api client
  useEffect(() => {
    const onUnauth = () => setBanker(null);
    window.addEventListener('spendsense:unauthorized', onUnauth);
    return () => window.removeEventListener('spendsense:unauthorized', onUnauth);
  }, []);

  const login = useCallback(async (email, password) => {
    const res = await api('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ email, password }),
    });
    tokenStore.set(res.access_token);
    setBanker(res.banker);
    return res.banker;
  }, []);

  const logout = useCallback(() => {
    tokenStore.clear();
    setBanker(null);
  }, []);

  return (
    <AuthContext.Provider value={{ banker, loading, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
