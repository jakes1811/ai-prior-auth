import { createContext, type ReactNode, useCallback, useEffect, useMemo, useState } from "react";

import { type AuthenticatedUser, getCurrentUser, loginRequest, logoutRequest, refreshToken } from "@/lib/api";

interface AuthContextValue {
  user: AuthenticatedUser | null;
  accessToken: string | null;
  isLoading: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

export const AuthContext = createContext<AuthContextValue | undefined>(undefined);
const ACCESS_KEY = "prior-auth.access-token";
const REFRESH_KEY = "prior-auth.refresh-token";

function persistTokens(accessToken: string, refreshTokenValue: string) {
  sessionStorage.setItem(ACCESS_KEY, accessToken);
  sessionStorage.setItem(REFRESH_KEY, refreshTokenValue);
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthenticatedUser | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(() => sessionStorage.getItem(ACCESS_KEY));
  const [isLoading, setIsLoading] = useState(true);

  const clearSession = useCallback(() => {
    sessionStorage.removeItem(ACCESS_KEY);
    sessionStorage.removeItem(REFRESH_KEY);
    setAccessToken(null);
    setUser(null);
  }, []);

  const hydrate = useCallback(async () => {
    const accessToken = sessionStorage.getItem(ACCESS_KEY);
    const storedRefreshToken = sessionStorage.getItem(REFRESH_KEY);
    if (!accessToken || !storedRefreshToken) return;
    try {
      setUser(await getCurrentUser(accessToken));
    } catch {
      try {
        const tokens = await refreshToken(storedRefreshToken);
        persistTokens(tokens.access_token, tokens.refresh_token);
        setAccessToken(tokens.access_token);
        setUser(await getCurrentUser(tokens.access_token));
      } catch {
        clearSession();
      }
    }
  }, [clearSession]);

  useEffect(() => { hydrate().finally(() => setIsLoading(false)); }, [hydrate]);

  const login = useCallback(async (email: string, password: string) => {
    const tokens = await loginRequest(email, password);
    persistTokens(tokens.access_token, tokens.refresh_token);
    setAccessToken(tokens.access_token);
    setUser(await getCurrentUser(tokens.access_token));
  }, []);

  const logout = useCallback(async () => {
    const accessToken = sessionStorage.getItem(ACCESS_KEY);
    const refreshTokenValue = sessionStorage.getItem(REFRESH_KEY);
    try {
      if (accessToken && refreshTokenValue) await logoutRequest(accessToken, refreshTokenValue);
    } finally {
      clearSession();
    }
  }, [clearSession]);

  const value = useMemo(() => ({ user, accessToken, isLoading, login, logout }), [user, accessToken, isLoading, login, logout]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
