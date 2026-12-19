import { AlertTriangle, Bot, Check, Clock3, X } from "lucide-react";
import { useState } from "react";
import GuaranteeBadge from "../../components/GuaranteeBadge.jsx";

const contractors = [
  ["10000000-0000-4000-8000-000000000004", "Cuadrilla Pintura Demo"],
  ["10000000-0000-4000-8000-000000000005", "Cuadrilla Cerrajería Demo"],
  ["10000000-0000-4000-8000-000000000006", "Cuadrilla Instalaciones Demo"],
  ["10000000-0000-4000-8000-000000000007", "Cuadrilla Terminaciones Demo"],
];

export default function ConfirmProposalCard({ proposal, onClose, onConfirm, busy }) {
  const [category, setCategory] = useState(proposal.categoria || "");
  const [severity, setSeverity] = useState(proposal.severidad || "media");
  const [responsibleId, setResponsibleId] = useState(proposal.responsable_id || contractors[0][0]);
  const [description, setDescription] = useState(proposal.descripcion || "");
  const [deadlineSeconds, setDeadlineSeconds] = useState(
    proposal.plazo_sugerido_seg || (proposal.severidad === "alta" ? 60 : 120),
  );
  const [error, setError] = useState("");

  async function submit(event) {
    event.preventDefault();
    setError("");
    try {
      await onConfirm({
        categoria: category,
        severidad: severity,
        responsable_id: responsibleId,
        responsable: contractors.find(([id]) => id === responsibleId)?.[1],
        plazo_limite_seg: Number(deadlineSeconds),
        descripcion: description,
        especialidad: proposal.especialidad,
        plazo_limite: proposal.plazo_limite,
      });
    } catch (err) {
      setError(err.message || "No se pudo confirmar la asignación.");
    }
  }

  return (
    <div className="overlay-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose(); }}>
      <section className="modal-panel max-w-xl" role="dialog" aria-modal="true" aria-labelledby="proposal-title">
        <div className="flex items-start justify-between border-b border-slate-100 px-5 py-4 sm:px-6">
          <div className="flex items-start gap-3">
            <span className="grid h-10 w-10 place-items-center rounded-xl bg-violet-50 text-violet-700"><Bot size={20} /></span>
            <div>
              <p className="eyebrow">Revisión humana requerida</p>
              <h2 id="proposal-title" className="mt-1 text-lg font-bold text-ink">Propuesta de BrickIA</h2>
            </div>
          </div>
          <button onClick={onClose} className="icon-button" aria-label="Cerrar propuesta"><X size={18} /></button>
        </div>
        <form onSubmit={submit}>
          <div className="space-y-4 px-5 py-5 sm:px-6">
            <div className="flex items-center gap-2 rounded-xl bg-violet-50 px-3 py-2.5 text-xs font-semibold text-violet-800">
              <Bot size={15} /> Propuesto por BrickIA · revisa antes de notificar
            </div>
            {proposal.duplicado_de_id && (
              <div className="flex gap-2 rounded-xl bg-amber-50 p-3 text-sm leading-5 text-amber-800">
                <AlertTriangle size={17} className="mt-0.5 shrink-0" />
                Posible duplicado: hay otra observación abierta en este recinto.
              </div>
            )}
            {proposal.foto_antes_url && <img src={proposal.foto_antes_url} alt="Foto del hallazgo" className="h-36 w-full rounded-xl object-cover" />}
            <div className="grid gap-4 sm:grid-cols-2">
              <label className="field-label">
                Clasificación
                <input className="input-control mt-2" value={category} onChange={(event) => setCategory(event.target.value)} required />
              </label>
              <label className="field-label">
                Severidad
                <select className="input-control mt-2" value={severity} onChange={(event) => setSeverity(event.target.value)}>
                  <option value="baja">Baja</option>
                  <option value="media">Media</option>
                  <option value="alta">Alta</option>
                </select>
              </label>
            </div>
            <label className="field-label block">
              Responsable sugerido
              <select className="input-control mt-2" value={responsibleId} onChange={(event) => setResponsibleId(event.target.value)}>
                {contractors.map(([id, name]) => <option key={id} value={id}>{name}</option>)}
              </select>
            </label>
            <label className="field-label block">
              Plazo límite (segundos)
              <input
                className="input-control mt-2"
                type="number"
                min="1"
                max="31536000"
                value={deadlineSeconds}
                onChange={(event) => setDeadlineSeconds(event.target.value)}
                required
              />
            </label>
            <label className="field-label block">
              Descripción
              <textarea className="input-control mt-2 min-h-20" value={description} onChange={(event) => setDescription(event.target.value)} required />
            </label>
            <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
              <GuaranteeBadge guarantee={proposal.garantia_lguc} />
              <span className="inline-flex items-center gap-1.5"><Clock3 size={14} /> Propuesta inicial: {proposal.plazo_sugerido_seg || (proposal.severidad === "alta" ? 60 : 120)} s</span>
            </div>
            {error && <p role="alert" className="text-sm text-rose-700">{error}</p>}
          </div>
          <div className="flex flex-col-reverse gap-2 border-t border-slate-100 p-4 sm:flex-row sm:justify-end sm:px-6">
            <button type="button" onClick={onClose} className="secondary-button justify-center">Revisar después</button>
            <button className="primary-button justify-center" disabled={busy}>
              <Check size={16} /> {busy ? "Confirmando…" : "Confirmar y notificar"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
