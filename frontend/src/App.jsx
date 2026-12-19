import { AlertCircle, CheckCircle2, LoaderCircle, RefreshCw, WifiOff } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "./api/client.js";
import { DEMO_FLOOR_ID, services } from "./api/services.js";
import Navbar from "./components/Navbar.jsx";
import { useAuth } from "./context/AuthContext.jsx";
import LoginPage from "./modules/auth/LoginPage.jsx";
import DashboardView from "./modules/panel/DashboardView.jsx";
import ObservacionesTable from "./modules/panel/ObservacionesTable.jsx";
import VerificationModal from "./modules/panel/VerificationModal.jsx";
import PlanoView from "./modules/plano/PlanoView.jsx";

function normalizeObservations(response) {
  if (Array.isArray(response)) return response;
  return response?.items || response?.observaciones || [];
}

function normalizePlano(response) {
  if (Array.isArray(response)) return { departamentos: response };
  return response || { departamentos: [] };
}

function saveBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export default function App() {
  const { user, isAuthenticated, logout } = useAuth();
  const [page, setPage] = useState(user?.rol === "inspector" ? "plano" : "panel");
  const [plano, setPlano] = useState({ departamentos: [] });
  const [observations, setObservations] = useState([]);
  const [dashboard, setDashboard] = useState(null);
  const [selectedObservation, setSelectedObservation] = useState(null);
  const [modalOpen, setModalOpen] = useState(false);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [connectionError, setConnectionError] = useState("");
  const [actionMessage, setActionMessage] = useState("");
  const refreshLock = useRef(false);
  const refreshQueued = useRef(false);
  const refreshDataRef = useRef(null);
  const canSeeDashboard = ["administrador", "postventa"].includes(user?.rol);

  useEffect(() => {
    setPage(user?.rol === "inspector" ? "plano" : "panel");
  }, [user?.id, user?.rol]);

  const refreshData = useCallback(async (background = false) => {
    if (refreshLock.current) {
      refreshQueued.current = true;
      return;
    }
    refreshLock.current = true;
    if (background) setRefreshing(true);
    try {
      const [nextPlano, nextObservations, nextDashboard] = await Promise.all([
        services.getPlano(DEMO_FLOOR_ID),
        services.getObservaciones(),
        canSeeDashboard ? services.getDashboard() : Promise.resolve(null),
      ]);
      setPlano(normalizePlano(nextPlano));
      setObservations(normalizeObservations(nextObservations));
      if (nextDashboard) setDashboard(nextDashboard);
      setConnectionError("");
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) {
        logout();
      } else {
        setConnectionError(error.message || "No se pudieron actualizar los datos.");
      }
    } finally {
      setLoading(false);
      setRefreshing(false);
      refreshLock.current = false;
      if (refreshQueued.current) {
        refreshQueued.current = false;
        window.setTimeout(() => refreshDataRef.current?.(true), 0);
      }
    }
  }, [canSeeDashboard, logout]);
  refreshDataRef.current = refreshData;

  useEffect(() => {
    if (!isAuthenticated) return undefined;
    refreshData(false);
    return undefined;
  }, [isAuthenticated, refreshData]);

  useEffect(() => {
    if (!isAuthenticated || modalOpen) return undefined;
    const timer = window.setInterval(() => refreshData(true), 5000);
    return () => window.clearInterval(timer);
  }, [isAuthenticated, modalOpen, refreshData]);

  useEffect(() => {
    if (!actionMessage) return undefined;
    const timer = window.setTimeout(() => setActionMessage(""), 3800);
    return () => window.clearTimeout(timer);
  }, [actionMessage]);

  async function handleCreate(payload) {
    const created = await services.analizarObservacion(payload);
    setObservations((current) => [created, ...current.filter((item) => item.id !== created.id)]);
    setActionMessage("Propuesta creada. Revisa y confirma la asignación.");
    return created;
  }

  async function handleConfirm(id, changes) {
    const result = await services.confirmarAsignacion(id, changes);
    setActionMessage(
      result?.notificacion === "enviada"
        ? "Asignación confirmada y notificación enviada por Telegram."
        : result?.notificacion === "simulada"
          ? "Asignación confirmada en modo demo; Telegram no envió un mensaje real."
          : `Asignación confirmada, pero Telegram no notificó al responsable (${result?.notificacion || "estado desconocido"}).`,
    );
    await refreshData(false);
  }

  async function handleVerify(id, payload) {
    const result = await services.verificar(id, payload);
    setActionMessage(
      payload.aprobado
        ? "Observación cerrada con aprobación del inspector."
        : result?.notificacion === "enviada"
          ? "Evidencia rechazada y notificación enviada para corrección."
          : result?.notificacion === "simulada"
            ? "Evidencia rechazada en modo demo; Telegram no envió un mensaje real."
            : `Evidencia rechazada, pero Telegram no notificó al responsable (${result?.notificacion || "estado desconocido"}).`,
    );
    await refreshData(false);
  }

  async function handleEvidence(id, file) {
    await services.enviarEvidencia(id, file);
    setActionMessage("Evidencia recibida. Queda pendiente de revisión humana.");
    await refreshData(false);
  }

  async function openObservation(item) {
    setSelectedObservation(item);
    setModalOpen(true);
    try {
      const detail = await services.getObservacion(item.id);
      setSelectedObservation(detail);
    } catch (error) {
      setConnectionError(error.message || "No se pudo cargar el detalle completo.");
    }
  }

  async function handleDownloadActa(departmentId, departmentName) {
    try {
      const blob = await services.descargarActa(departmentId);
      saveBlob(blob, `Acta-${departmentName.replaceAll(" ", "-")}.pdf`);
      setActionMessage("Acta descargada.");
    } catch (error) {
      setConnectionError(error.message || "No se pudo descargar el acta.");
    }
  }

  if (!isAuthenticated) return <LoginPage />;

  if (loading) {
    return (
      <div className="grid min-h-screen place-items-center bg-canvas">
        <div className="text-center">
          <LoaderCircle className="mx-auto animate-spin text-brand-600" size={30} />
          <p className="mt-3 text-sm font-medium text-slate-500">Cargando BrickIA…</p>
        </div>
      </div>
    );
  }

  const showPlano = page === "plano" && user?.rol === "inspector";
  const showDashboard = page === "panel" && canSeeDashboard;
  const tableObservations =
    user?.rol === "inspector" && page === "panel"
      ? observations.filter((item) =>
          ["borrador_ia", "pendiente_verificacion", "rechazada"].includes(item.estado),
        )
      : observations;

  return (
    <div className="min-h-screen bg-canvas">
      <Navbar page={page} onNavigate={setPage} />
      {connectionError && (
        <div className="mx-auto mt-4 flex max-w-[1440px] items-center justify-between gap-3 px-4 sm:px-7">
          <div role="status" className="flex flex-1 items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3 py-2.5 text-xs text-amber-900">
            <WifiOff size={15} className="shrink-0" />
            <span>{connectionError} Se reintentará automáticamente.</span>
          </div>
          <button onClick={() => refreshData(true)} className="icon-button bg-white" aria-label="Reintentar actualización"><RefreshCw size={16} /></button>
        </div>
      )}
      {showPlano ? (
        <PlanoView
          plano={plano}
          observations={observations}
          onCreate={handleCreate}
          onConfirm={handleConfirm}
          onOpenModal={openObservation}
          onModalOpenChange={setModalOpen}
          refreshing={refreshing}
        />
      ) : (
        <main className="mx-auto max-w-[1440px] px-4 pb-28 pt-6 sm:px-7 sm:pt-8 md:pb-10">
          <div className="mb-6 flex flex-col justify-between gap-3 sm:flex-row sm:items-end">
            <div>
              <p className="eyebrow">{showDashboard ? "Oficina técnica · Postventa" : "Control de calidad"}</p>
              <h1 className="page-title mt-1">{showDashboard ? "Resumen del proyecto" : user?.rol === "inspector" && page === "panel" ? "Revisiones pendientes" : "Seguimiento de observaciones"}</h1>
              <p className="mt-1 text-sm text-slate-500">Edificio Demo Sur <span className="mx-1.5 text-slate-300">/</span> Piso 4</p>
            </div>
            <div className="flex items-center gap-2 text-xs text-slate-500">
              {refreshing ? <RefreshCw size={14} className="animate-spin text-brand-600" /> : <span className="h-2 w-2 rounded-full bg-emerald-500" />}
              Sincronización cada 5 segundos
            </div>
          </div>
          {showDashboard && (
            <div className="mb-5 flex items-center gap-2 rounded-xl border border-brand-100 bg-brand-50 px-3 py-2.5 text-xs text-brand-800">
              <CheckCircle2 size={15} /> Agente supervisado: toda asignación y cierre requiere confirmación humana.
            </div>
          )}
          {showDashboard && <DashboardView dashboard={dashboard} plano={plano} observations={observations} onDownloadActa={handleDownloadActa} />}
          {showDashboard && <div className="h-5" />}
          <ObservacionesTable observations={tableObservations} onOpen={openObservation} role={user?.rol} />
        </main>
      )}

      {selectedObservation && modalOpen && (
        <VerificationModal
          observation={selectedObservation}
          onClose={() => { setSelectedObservation(null); setModalOpen(false); refreshData(true); }}
          onVerify={handleVerify}
          onUploadEvidence={handleEvidence}
          role={user?.rol}
        />
      )}

      {actionMessage && (
        <div role="status" className="toast-message">
          <CheckCircle2 size={17} className="shrink-0 text-emerald-600" />
          <span>{actionMessage}</span>
          <button onClick={() => setActionMessage("")} className="ml-2 text-slate-400 hover:text-slate-700" aria-label="Cerrar notificación"><AlertCircle size={15} /></button>
        </div>
      )}
    </div>
  );
}
