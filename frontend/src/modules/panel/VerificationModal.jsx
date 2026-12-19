import { AlertTriangle, Bot, Check, Clock3, ImagePlus, MessageSquare, X } from "lucide-react";
import { useEffect, useState } from "react";
import GuaranteeBadge from "../../components/GuaranteeBadge.jsx";
import StatusBadge from "../../components/StatusBadge.jsx";

function PhotoPanel({ title, src, emptyText, onFile }) {
  return (
    <div>
      <div className="mb-2 flex items-center justify-between">
        <p className="text-xs font-bold uppercase tracking-wide text-slate-500">{title}</p>
        {onFile && (
          <label className="inline-flex cursor-pointer items-center gap-1 text-xs font-semibold text-brand-700 hover:text-brand-800">
            <ImagePlus size={14} /> Subir evidencia
            <input className="sr-only" type="file" accept="image/*" capture="environment" onChange={(event) => onFile(event.target.files?.[0] || null)} />
          </label>
        )}
      </div>
      {src ? <img src={src} alt={title} className="h-48 w-full rounded-xl bg-slate-100 object-cover" /> : (
        <div className="grid h-48 place-items-center rounded-xl border border-dashed border-slate-300 bg-slate-50 px-4 text-center text-xs text-slate-400">{emptyText}</div>
      )}
    </div>
  );
}

export default function VerificationModal({ observation, onClose, onVerify, onUploadEvidence, role }) {
  const [comment, setComment] = useState("");
  const [showReject, setShowReject] = useState(false);
  const [evidence, setEvidence] = useState(null);
  const [evidencePreview, setEvidencePreview] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const canVerify = role === "inspector" && observation.estado === "pendiente_verificacion";
  const canConfirmDraft = role === "inspector" && observation.estado === "borrador_ia";

  useEffect(() => {
    if (!evidence) {
      setEvidencePreview("");
      return undefined;
    }
    const url = URL.createObjectURL(evidence);
    setEvidencePreview(url);
    return () => URL.revokeObjectURL(url);
  }, [evidence]);

  async function verify(approved) {
    if (!approved && !comment.trim()) {
      setError("Agrega un comentario para indicar qué debe corregirse.");
      return;
    }
    setError("");
    setBusy(true);
    try {
      await onVerify(observation.id, { aprobado: approved, comentario: comment.trim() || null });
      onClose();
    } catch (err) {
      setError(err.message || "No se pudo guardar la verificación.");
    } finally {
      setBusy(false);
    }
  }

  async function upload() {
    if (!evidence) {
      setError("Selecciona una foto de evidencia primero.");
      return;
    }
    setError("");
    setBusy(true);
    try {
      await onUploadEvidence(observation.id, evidence);
      onClose();
    } catch (err) {
      setError(err.message || "No se pudo subir la evidencia.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="overlay-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <section className="modal-panel max-w-4xl" role="dialog" aria-modal="true" aria-labelledby="verification-title">
        <div className="flex items-start justify-between border-b border-slate-100 px-5 py-4 sm:px-6">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <p className="eyebrow">{observation.departamento} · {observation.recinto}</p>
              <StatusBadge status={observation.estado} />
            </div>
            <h2 id="verification-title" className="mt-1 text-xl font-bold text-ink">{observation.categoria}</h2>
          </div>
          <button onClick={onClose} className="icon-button" aria-label="Cerrar detalle"><X size={18} /></button>
        </div>
        <div className="modal-scroll grid gap-5 px-5 py-5 lg:grid-cols-[1.4fr_.8fr] sm:px-6">
          <div>
            <div className="grid gap-3 sm:grid-cols-2">
              <PhotoPanel title="Antes" src={observation.foto_antes_url} emptyText="No hay imagen de origen." />
              <PhotoPanel
                title="Después"
                src={evidencePreview || observation.foto_despues_url}
                emptyText={observation.estado === "asignada" ? "El responsable aún no envía evidencia." : "Sin evidencia posterior."}
                onFile={["asignada", "rechazada"].includes(observation.estado) ? setEvidence : undefined}
              />
            </div>
            {["asignada", "rechazada"].includes(observation.estado) && role === "inspector" && evidence && (
              <button onClick={upload} disabled={busy} className="primary-button mt-3 justify-center">
                {busy ? "Subiendo…" : "Enviar evidencia para revisión"}
              </button>
            )}
            {observation.comparacion_ia && (
              <div className="mt-4 rounded-xl border border-violet-100 bg-violet-50/70 p-3">
                <p className="flex items-center gap-2 text-xs font-bold text-violet-800"><Bot size={15} /> Pre-análisis de BrickIA · no es una aprobación</p>
                <p className="mt-1.5 text-sm leading-5 text-violet-900">{observation.comparacion_ia.resumen || observation.comparacion_ia}</p>
              </div>
            )}
            <div className="mt-5">
              <p className="text-xs font-bold uppercase tracking-wide text-slate-500">Descripción</p>
              <p className="mt-2 text-sm leading-6 text-slate-700">{observation.descripcion}</p>
            </div>
            {canVerify && (
              <div className="mt-5 rounded-xl border border-amber-200 bg-amber-50/70 p-4">
                <p className="flex items-center gap-2 text-sm font-bold text-amber-900"><AlertTriangle size={16} /> Acción del inspector requerida</p>
                <p className="mt-1 text-xs leading-5 text-amber-800">BrickIA no cierra observaciones automáticamente. Compara la evidencia y decide.</p>
                {showReject && (
                  <label className="field-label mt-3 block">
                    Comentario de rechazo <span className="text-rose-600">*</span>
                    <textarea className="input-control mt-2 min-h-20 bg-white" value={comment} onChange={(event) => setComment(event.target.value)} placeholder="Indica qué falta corregir…" />
                  </label>
                )}
              </div>
            )}
          </div>
          <aside className="space-y-4">
            <div className="rounded-xl border border-slate-100 p-4">
              <p className="text-xs font-bold uppercase tracking-wide text-slate-500">Seguimiento</p>
              <dl className="mt-3 space-y-3 text-sm">
                <div className="flex justify-between gap-3"><dt className="text-slate-500">Responsable</dt><dd className="text-right font-medium text-ink">{observation.responsable || "Sin asignar"}</dd></div>
                <div className="flex justify-between gap-3"><dt className="text-slate-500">Especialidad</dt><dd className="text-right font-medium capitalize text-ink">{observation.especialidad?.replaceAll("_", " ") || "—"}</dd></div>
                <div className="flex justify-between gap-3"><dt className="text-slate-500">Severidad</dt><dd className="text-right font-semibold capitalize text-ink">{observation.severidad || "—"}</dd></div>
                <div className="flex justify-between gap-3"><dt className="text-slate-500">Plazo</dt><dd className="inline-flex items-center gap-1 text-right text-xs font-medium text-ink"><Clock3 size={13} /> {observation.plazo_limite ? new Date(observation.plazo_limite).toLocaleString("es-CL", { dateStyle: "short", timeStyle: "short" }) : "Pendiente"}</dd></div>
              </dl>
              <div className="mt-3 border-t border-slate-100 pt-3"><GuaranteeBadge guarantee={observation.garantia_lguc} /></div>
            </div>
            <div className="rounded-xl border border-slate-100 p-4">
              <p className="mb-3 text-xs font-bold uppercase tracking-wide text-slate-500">Historial auditable</p>
              <ol className="space-y-3">
                {(observation.historial || []).map((item, index) => (
                  <li key={`${item.accion}-${index}`} className="relative flex gap-2.5">
                    <span className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-brand-500" />
                    <span className="min-w-0">
                      <span className="block text-xs font-semibold text-slate-700">{item.accion}</span>
                      <span className="mt-0.5 block text-[10px] text-slate-400">{item.usuario || "Sistema"} · {item.timestamp ? new Date(item.timestamp).toLocaleString("es-CL") : ""}</span>
                    </span>
                  </li>
                ))}
                {!observation.historial?.length && <li className="text-xs text-slate-400">Sin eventos registrados.</li>}
              </ol>
            </div>
          </aside>
          {error && <p role="alert" className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700 lg:col-span-2">{error}</p>}
        </div>
        {(canVerify || canConfirmDraft) && (
          <div className="flex flex-col-reverse gap-2 border-t border-slate-100 p-4 sm:flex-row sm:justify-end sm:px-6">
            {canVerify && (
              <>
                <button onClick={() => showReject ? verify(false) : setShowReject(true)} className="danger-button justify-center" disabled={busy}>
                  {showReject ? "Confirmar rechazo" : "Rechazar evidencia"}
                </button>
                <button onClick={() => verify(true)} className="primary-button justify-center" disabled={busy}>
                  <Check size={16} /> Aprobar y cerrar
                </button>
              </>
            )}
            {canConfirmDraft && (
              <p className="mr-auto flex items-center gap-2 text-xs text-slate-500"><MessageSquare size={15} /> Confirma la asignación desde el plano para notificar al responsable.</p>
            )}
          </div>
        )}
      </section>
    </div>
  );
}
