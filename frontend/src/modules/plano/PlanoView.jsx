import { AlertTriangle, Camera, ChevronDown, MapPin, Plus, RefreshCw } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import SemaforoBadge from "../../components/SemaforoBadge.jsx";
import StatusBadge from "../../components/StatusBadge.jsx";
import CaptureDrawer from "./CaptureDrawer.jsx";
import ConfirmProposalCard from "./ConfirmProposalCard.jsx";

function RoomCard({ room, observations, selected, onSelect }) {
  const roomItems = observations.filter((item) => item.recinto_id === room.id && item.estado !== "cerrada");
  const status = room.semaforo || (roomItems.some((item) => item.estado === "escalada") ? "rojo" : roomItems.length ? "amarillo" : "verde");
  return (
    <button
      onClick={() => onSelect(room)}
      className={`absolute flex flex-col items-start justify-between rounded-xl border-2 p-2 text-left transition-all sm:p-3 ${selected ? "z-10 border-brand-600 bg-brand-50/90 shadow-lg ring-2 ring-brand-100" : status === "rojo" ? "border-rose-300 bg-rose-50/75 hover:bg-rose-100" : status === "amarillo" ? "border-amber-300 bg-amber-50/70 hover:bg-amber-100" : "border-slate-300 bg-white/80 hover:border-brand-400 hover:bg-white"}`}
      style={{
        left: `${(room.coords_plano?.x ?? room.plano_x ?? 0.05) * 100}%`,
        top: `${(room.coords_plano?.y ?? room.plano_y ?? 0.05) * 100}%`,
        width: `${(room.coords_plano?.w ?? room.plano_w ?? 0.35) * 100}%`,
        height: `${(room.coords_plano?.h ?? room.plano_h ?? 0.3) * 100}%`,
      }}
      aria-pressed={selected}
    >
      <span className="flex w-full items-start justify-between gap-1">
        <span className="text-[10px] font-bold leading-tight text-ink sm:text-xs">{room.nombre}</span>
        {roomItems.length > 0 && <span className={`grid h-5 min-w-5 place-items-center rounded-full px-1 text-[10px] font-bold text-white ${status === "rojo" ? "bg-rose-600" : "bg-amber-500"}`}>{roomItems.length}</span>}
      </span>
      <SemaforoBadge status={status} compact />
    </button>
  );
}

export default function PlanoView({ plano, observations, onCreate, onConfirm, onOpenModal, onModalOpenChange, refreshing }) {
  const departments = plano?.departamentos || [];
  const [departmentId, setDepartmentId] = useState(departments[0]?.id || "dept-401");
  const [selectedRoom, setSelectedRoom] = useState(null);
  const [captureOpen, setCaptureOpen] = useState(false);
  const [proposal, setProposal] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const department = departments.find((item) => item.id === departmentId) || departments[0];
  const rooms = department?.recintos || [];
  const departmentObservations = useMemo(
    () => observations.filter((item) => item.departamento === department?.nombre || item.departamento_id === department?.id),
    [observations, department],
  );
  const openCount = departmentObservations.filter((item) => item.estado !== "cerrada").length;
  const red = rooms.some((room) => room.semaforo === "rojo") || departmentObservations.some((item) => item.estado === "escalada");

  useEffect(() => {
    onModalOpenChange(captureOpen || Boolean(proposal));
  }, [captureOpen, proposal, onModalOpenChange]);

  async function createObservation(payload) {
    setBusy(true);
    setError("");
    try {
      const created = await onCreate({ ...payload, recintoId: selectedRoom.id });
      setProposal(created);
      setCaptureOpen(false);
    } catch (err) {
      setError(err.message || "No se pudo analizar la observación.");
    } finally {
      setBusy(false);
    }
  }

  async function confirmProposal(changes) {
    setBusy(true);
    setError("");
    try {
      await onConfirm(proposal.id, changes);
      setProposal(null);
    } catch (err) {
      setError(err.message || "No se pudo confirmar la asignación.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="mx-auto max-w-[1440px] px-4 pb-28 pt-6 sm:px-7 sm:pt-8 md:pb-10">
      <div className="mb-6 flex flex-col justify-between gap-4 sm:flex-row sm:items-end">
        <div>
          <p className="eyebrow">Módulo de terreno · Inspector</p>
          <h1 className="page-title mt-1">Plano de inspección</h1>
          <p className="mt-1 text-sm text-slate-500">Selecciona un recinto para registrar una observación.</p>
        </div>
        <div className="flex items-center gap-2 text-xs text-slate-500">
          {refreshing ? <RefreshCw size={14} className="animate-spin" /> : <span className="h-2 w-2 rounded-full bg-emerald-500" />}
          Actualizado en tiempo real
        </div>
      </div>

      <div className="grid gap-5 xl:grid-cols-[minmax(0,1.35fr)_minmax(330px,.65fr)]">
        <section className="surface-card overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
            <div>
              <p className="font-bold text-ink">Edificio Demo Sur</p>
              <p className="mt-0.5 text-xs text-slate-500">Piso 4 · Recintos interactivos</p>
            </div>
            <label className="relative">
              <span className="sr-only">Departamento</span>
              <select className="select-control pr-9" value={department?.id || departmentId} onChange={(event) => { setDepartmentId(event.target.value); setSelectedRoom(null); }}>
                {departments.map((item) => <option key={item.id} value={item.id}>{item.nombre}</option>)}
              </select>
              <ChevronDown size={15} className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-slate-500" />
            </label>
          </div>
          <div className="p-3 sm:p-6">
            <div className="relative mx-auto aspect-[1.28/1] w-full max-w-[760px] overflow-hidden rounded-2xl border border-slate-200 bg-[#f0eee8] p-2 sm:p-4">
              <div className="absolute inset-[5%] rounded-lg border-[5px] border-slate-500/70 bg-[#e6e3db]">
                <div className="absolute inset-[2%] rounded border border-slate-300 bg-[#faf9f5]" />
                <div className="absolute left-[53%] top-0 h-full border-l-[5px] border-slate-500/70" />
                <div className="absolute left-0 top-[45%] w-[53%] border-t-[5px] border-slate-500/70" />
                <div className="absolute left-[53%] top-[35%] w-[43%] border-t-[5px] border-slate-500/70" />
                <div className="absolute left-[53%] top-[62%] h-[38%] border-l-[5px] border-slate-500/70" />
              </div>
              {rooms.map((room) => (
                <RoomCard key={room.id} room={room} observations={observations} selected={selectedRoom?.id === room.id} onSelect={setSelectedRoom} />
              ))}
              <div className="absolute bottom-3 left-3 flex items-center gap-2 rounded-lg bg-white/90 px-2.5 py-1.5 text-[10px] font-medium text-slate-500 shadow-sm sm:bottom-5 sm:left-5 sm:text-xs">
                <MapPin size={13} className="text-brand-600" /> Plano esquemático
              </div>
            </div>
            <div className="mt-4 flex flex-wrap items-center gap-x-4 gap-y-2 text-xs text-slate-500">
              <span className="font-semibold text-slate-700">Semáforo:</span>
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-emerald-500" /> Sin pendientes</span>
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-amber-400" /> Observación abierta</span>
              <span className="flex items-center gap-1.5"><span className="h-2.5 w-2.5 rounded-full bg-rose-500" /> Vencida o escalada</span>
            </div>
          </div>
        </section>

        <aside className="space-y-5">
          <section className={`surface-card p-5 ${red ? "border-rose-200" : ""}`}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="text-sm font-bold text-ink">{department?.nombre || "Departamento"}</p>
                <p className="mt-1 text-xs text-slate-500">{openCount} observaciones abiertas</p>
              </div>
              <SemaforoBadge status={red ? "rojo" : openCount ? "amarillo" : "verde"} />
            </div>
            {red && (
              <div className="mt-4 flex gap-2 rounded-xl bg-rose-50 p-3 text-xs leading-5 text-rose-800">
                <AlertTriangle size={16} className="mt-0.5 shrink-0" />
                Este departamento tiene observaciones escaladas. Revisa los plazos antes de coordinar la entrega.
              </div>
            )}
            <div className="mt-4 space-y-2">
              {departmentObservations.slice(0, 3).map((item) => (
                <button key={item.id} onClick={() => onOpenModal(item)} className="flex w-full items-center justify-between gap-2 rounded-xl border border-slate-100 px-3 py-2.5 text-left hover:bg-slate-50">
                  <span className="min-w-0">
                    <span className="block truncate text-xs font-semibold text-ink">{item.categoria}</span>
                    <span className="mt-0.5 block text-[11px] text-slate-500">{item.recinto}</span>
                  </span>
                  <StatusBadge status={item.estado} />
                </button>
              ))}
              {!departmentObservations.length && <p className="py-3 text-center text-xs text-slate-400">Sin observaciones para este departamento.</p>}
            </div>
          </section>

          <section className="surface-card p-5">
            <div className="flex items-start justify-between gap-3">
              <div>
                <h2 className="font-bold text-ink">{selectedRoom ? selectedRoom.nombre : "Selecciona un recinto"}</h2>
                <p className="mt-1 text-xs leading-5 text-slate-500">{selectedRoom ? `${department?.nombre} · listo para inspeccionar` : "Toca un recinto del plano para capturar un hallazgo."}</p>
              </div>
              <span className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-brand-50 text-brand-700"><Camera size={17} /></span>
            </div>
            <button
              className="primary-button mt-5 w-full justify-center"
              onClick={() => setCaptureOpen(true)}
              disabled={!selectedRoom}
            >
              <Plus size={17} /> Nueva observación
            </button>
            <p className="mt-3 text-center text-[11px] text-slate-400">Foto y nota · La asignación requiere confirmación</p>
          </section>
          {error && <p role="alert" className="rounded-xl bg-rose-50 p-3 text-sm text-rose-700">{error}</p>}
        </aside>
      </div>

      {captureOpen && <CaptureDrawer room={selectedRoom} onClose={() => setCaptureOpen(false)} onSubmit={createObservation} busy={busy} />}
      {proposal && <ConfirmProposalCard proposal={proposal} onClose={() => setProposal(null)} onConfirm={confirmProposal} busy={busy} />}
    </div>
  );
}
