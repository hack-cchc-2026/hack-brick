import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { clearToken, getToken, saveToken } from "../api/client.js";
import { services } from "../api/services.js";

const AuthContext = createContext(null);
const USER_KEY = "brickia_usuario";

function readStoredUser() {
  try {
    const stored = localStorage.getItem(USER_KEY);
    return stored ? JSON.parse(stored) : null;
  } catch {
    localStorage.removeItem(USER_KEY);
    return null;
  }
}

export function AuthProvider({ children }) {
  const [token, setToken] = useState(getToken);
  const [user, setUser] = useState(readStoredUser);

  const logout = useCallback(() => {
    clearToken();
    localStorage.removeItem(USER_KEY);
    setToken(null);
    setUser(null);
  }, []);

  useEffect(() => {
    const handleUnauthorized = () => logout();
    window.addEventListener("brickia:unauthorized", handleUnauthorized);
    return () => window.removeEventListener("brickia:unauthorized", handleUnauthorized);
  }, [logout]);

  const login = useCallback(async (email, password) => {
    const response = await services.login(email, password);
    const nextUser = response.usuario;
    if (!response.access_token || !nextUser?.id || !nextUser?.rol) {
      throw new Error("El servidor devolvió una respuesta de inicio de sesión incompleta.");
    }
    saveToken(response.access_token);
    localStorage.setItem(USER_KEY, JSON.stringify(nextUser));
    setToken(response.access_token);
    setUser(nextUser);
    return nextUser;
  }, []);

  const value = useMemo(
    () => ({ token, user, isAuthenticated: Boolean(token && user), login, logout }),
    [token, user, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth debe usarse dentro de AuthProvider");
  return context;
}
