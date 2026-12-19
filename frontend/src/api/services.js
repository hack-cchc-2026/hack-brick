import { apiBlob, apiJson } from "./client.js";
import * as mocks from "./mocks.js";

export const USE_MOCKS = import.meta.env.VITE_USE_MOCKS !== "false";
export const DEMO_FLOOR_ID = "30000000-0000-4000-8000-000000000001";

const json = (value) => JSON.stringify(value);
const queryString = (filters = {}) => {
  const query = new URLSearchParams();
  Object.entries(filters).forEach(([key, value]) => {
    if (value) query.set(key, value);
  });
  const serialized = query.toString();
  return serialized ? `?${serialized}` : "";
};

export const services = {
  async login(email, password) {
    if (USE_MOCKS) return mocks.mockLogin(email, password);
    return apiJson("/api/auth/login", {
      method: "POST",
      body: json({ email, password }),
    });
  },
  async getPlano(piso = DEMO_FLOOR_ID) {
    if (USE_MOCKS) return mocks.mockGetPlano(piso);
    return apiJson(`/api/plano/${encodeURIComponent(piso)}`);
  },
  async getObservaciones(filters = {}) {
    if (USE_MOCKS) return mocks.mockGetObservaciones(filters);
    return apiJson(`/api/observaciones${queryString(filters)}`);
  },
  async getObservacion(id) {
    if (USE_MOCKS) return mocks.mockGetObservacion(id);
    return apiJson(`/api/observaciones/${encodeURIComponent(id)}`);
  },
  async analizarObservacion({ recintoId, etapa, fotoAntes, audioNota, textoNota }) {
    if (USE_MOCKS) {
      return mocks.mockAnalyzeObservation({
        recintoId,
        etapa,
        fotoAntes: fotoAntes ? URL.createObjectURL(fotoAntes) : null,
        textoNota,
      });
    }
    const formData = new FormData();
    formData.append("recinto_id", recintoId);
    formData.append("etapa", etapa);
    formData.append("foto_antes", fotoAntes);
    if (audioNota) formData.append("audio_nota", audioNota);
    if (textoNota) formData.append("texto_nota", textoNota);
    return apiJson("/api/observaciones/analizar", { method: "POST", body: formData });
  },
  async confirmarAsignacion(id, changes) {
    if (USE_MOCKS) return mocks.mockConfirmAsignacion(id, changes);
    return apiJson(`/api/observaciones/${encodeURIComponent(id)}/confirmar-asignacion`, {
      method: "PATCH",
      body: json({
        categoria: changes.categoria,
        severidad: changes.severidad,
        responsable_id: changes.responsable_id,
        plazo_limite_seg: changes.plazo_limite_seg ?? 3600,
        descripcion: changes.descripcion,
      }),
    });
  },
  async verificar(id, payload) {
    if (USE_MOCKS) return mocks.mockVerificar(id, payload);
    return apiJson(`/api/observaciones/${encodeURIComponent(id)}/verificar`, {
      method: "PATCH",
      body: json(payload),
    });
  },
  async enviarEvidencia(id, fotoDespues) {
    if (USE_MOCKS) {
      return mocks.mockEnviarEvidencia(
        id,
        fotoDespues ? URL.createObjectURL(fotoDespues) : null,
      );
    }
    const formData = new FormData();
    formData.append("foto_despues", fotoDespues);
    return apiJson(`/api/observaciones/${encodeURIComponent(id)}/evidencia-despues`, {
      method: "POST",
      body: formData,
    });
  },
  async getDashboard() {
    if (USE_MOCKS) return mocks.mockGetDashboard();
    return apiJson("/api/dashboard/kpis");
  },
  async descargarActa(departmentId) {
    if (USE_MOCKS) return mocks.mockGetActa(departmentId);
    return apiBlob(`/api/actas/${encodeURIComponent(departmentId)}`);
  },
};
