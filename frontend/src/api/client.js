const TOKEN_KEY = "brickia_access_token";

export class ApiError extends Error {
  constructor(message, status, detail = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.detail = detail;
  }
}

export function getToken() {
  return localStorage.getItem(TOKEN_KEY);
}

export function saveToken(token) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

export async function apiRequest(path, options = {}) {
  if (!path.startsWith("/api/")) {
    throw new Error("Las rutas de BrickIA deben comenzar con /api/");
  }

  const headers = new Headers(options.headers || {});
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const isFormData = options.body instanceof FormData;
  if (options.body && !isFormData && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  let response;
  try {
    response = await fetch(path, { ...options, headers });
  } catch (error) {
    throw new ApiError(
      "No se pudo conectar con BrickIA. Revisa que el backend esté disponible.",
      0,
      error,
    );
  }

  if (response.status === 401) {
    clearToken();
    window.dispatchEvent(new Event("brickia:unauthorized"));
  }

  if (!response.ok) {
    let detail = null;
    try {
      const payload = await response.json();
      detail = payload.detail ?? payload.message ?? payload;
    } catch {
      detail = response.statusText;
    }
    const message =
      typeof detail === "string"
        ? detail
        : `La solicitud falló (HTTP ${response.status}).`;
    throw new ApiError(message, response.status, detail);
  }

  if (response.status === 204) return null;
  return response;
}

export async function apiJson(path, options = {}) {
  const response = await apiRequest(path, options);
  return response.json();
}

export async function apiBlob(path) {
  const response = await apiRequest(path);
  return response.blob();
}
