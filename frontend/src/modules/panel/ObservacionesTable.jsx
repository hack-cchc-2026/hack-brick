import { ArrowUpRight, Search, SlidersHorizontal } from "lucide-react";
import { useMemo, useState } from "react";
import GuaranteeBadge from "../../components/GuaranteeBadge.jsx";
import StatusBadge from "../../components/StatusBadge.jsx";

const stages = {
  postventa: "Postventa",
};

function formatDue(value, status) {
  if (status === "cerrada") return "Completada";
  if (!value) return "Sin plazo";
  const date = new Date(value);
  const delta = date.getTime() - Date.now();
  if (delta < 0) return `Venció hace ${Math.max(1, Math.round(Math.abs(delta) / 60_000))} min`;
  if (delta < 3_600_000) return `En ${Math.max(1, Math.round(delta / 60_000))} min`;
  return date.toLocaleDateString("es-CL", { day: "2-digit", month: "short" });
}

export default function ObservacionesTable({ observations, onOpen, role }) {
  const [filters, setFilters] = useState({ estado: "", departamento: "", especialidad: "", etapa: "" });
  const [search, setSearch] = useState("");
  const [showFilters, setShowFilters] = useState(false);
  const departments = [...new Set(observations.map((item) => item.departamento).filter(Boolean))];
  const filtered = useMemo(() => observations.filter((item) => {
    const text = `${item.categoria} ${item.descripcion} ${item.recinto} ${item.departamento}`.toLowerCase();
    return (!filters.estado || item.estado === filters.estado)
      && (!filters.departamento || item.departamento === filters.departamento)
      && (!filters.especialidad || item.especialidad === filters.especialidad)
      && (!filters.etapa || item.etapa === filters.etapa)
      && (!search || text.includes(search.toLowerCase()));
  }), [observations, filters, search]);

  return (
    <section className="surface-card overflow-hidden">
      <div className="flex flex-col gap-4 border-b border-slate-100 px-5 py-5 lg:flex-row lg:items-center lg:justify-between">
        <div>
          <h2 className="text-lg font-bold text-ink">Observaciones</h2>
          <p className="mt-1 text-sm text-slate-500">{filtered.length} registros · actualizados en tiempo real</p>
        </div>
        <div className="flex flex-col gap-2 sm:flex-row">
          <label className="relative flex-1 sm:w-64">
            <Search size={16} className="absolute left-3 top-1/2 -translate-y-1/2 text-slate-400" />
            <input className="input-control pl-9" placeholder="Buscar observación…" value={search} onChange={(event) => setSearch(event.target.value)} />
          </label>
          <button onClick={() => setShowFilters((visible) => !visible)} className={showFilters ? "secondary-button border-brand-200 text-brand-700" : "secondary-button"}>
            <SlidersHorizontal size={16} /> Filtros
          </button>
        </div>
      </div>
      {showFilters && (
        <div className="grid gap-3 border-b border-slate-100 bg-slate-50/70 p-4 sm:grid-cols-2 xl:grid-cols-4">
          <select className="select-control w-full" aria-label="Filtrar por estado" value={filters.estado} onChange={(e) => setFilters({ ...filters, estado: e.target.value })}>
            <option value="">Todos los estados</option>
            {["borrador_ia", "asignada", "pendiente_verificacion", "rechazada", "cerrada", "escalada"].map((item) => <option key={item} value={item}>{item.replaceAll("_", " ")}</option>)}
          </select>
          <select className="select-control w-full" aria-label="Filtrar por departamento" value={filters.departamento} onChange={(e) => setFilters({ ...filters, departamento: e.target.value })}>
            <option value="">Todos los departamentos</option>
            {departments.map((item) => <option key={item}>{item}</option>)}
          </select>
          <select className="select-control w-full" aria-label="Filtrar por especialidad" value={filters.especialidad} onChange={(e) => setFilters({ ...filters, especialidad: e.target.value })}>
            <option value="">Todas las especialidades</option>
            {["pintura", "cerrajeria", "nivelacion", "instalaciones", "sanitaria_canerias", "estructura", "terminaciones"].map((item) => <option key={item} value={item}>{item.replaceAll("_", " ")}</option>)}
          </select>
          <select className="select-control w-full" aria-label="Filtrar por etapa" value={filters.etapa} onChange={(e) => setFilters({ ...filters, etapa: e.target.value })}>
            <option value="">Todas las etapas</option>
            {Object.entries(stages).map(([key, label]) => <option key={key} value={key}>{label}</option>)}
          </select>
        </div>
      )}
      <div className="overflow-x-auto">
        <table className="w-full min-w-[790px] border-collapse text-left">
          <thead>
            <tr className="border-b border-slate-100 bg-white text-[11px] font-bold uppercase tracking-wide text-slate-400">
              <th className="px-5 py-3">Observación</th>
              <th className="px-4 py-3">Departamento / recinto</th>
              <th className="px-4 py-3">Estado</th>
              <th className="px-4 py-3">Responsable</th>
              <th className="px-4 py-3">Plazo</th>
              <th className="px-4 py-3">Garantía</th>
              <th className="px-4 py-3"><span className="sr-only">Abrir</span></th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((item) => {
              const overdue = item.estado !== "cerrada" && item.plazo_limite && new Date(item.plazo_limite) < new Date();
              const needsAction = role === "inspector" && ["borrador_ia", "pendiente_verificacion", "rechazada"].includes(item.estado);
              return (
                <tr key={item.id} className="table-row cursor-pointer" onClick={() => onOpen(item)}>
                  <td className="max-w-[280px] px-5 py-4">
                    <div className="flex items-start gap-3">
                      <span className="mt-0.5 h-2.5 w-2.5 shrink-0 rounded-full" style={{ backgroundColor: item.severidad === "alta" ? "#dc5148" : item.severidad === "media" ? "#e5aa3a" : "#38a28e" }} />
                      <span className="min-w-0">
                        <span className="block truncate text-sm font-semibold text-ink">{item.categoria}</span>
                        <span className="mt-1 block truncate text-xs text-slate-500">{item.descripcion}</span>
                      </span>
                    </div>
                  </td>
                  <td className="px-4 py-4">
                    <span className="block text-sm font-medium text-slate-700">{item.departamento}</span>
                    <span className="mt-1 block text-xs text-slate-500">{item.recinto} · {stages[item.etapa] || item.etapa}</span>
                  </td>
                  <td className="px-4 py-4"><StatusBadge status={item.estado} /></td>
                  <td className="px-4 py-4 text-xs text-slate-600">{item.responsable || "Sin asignar"}</td>
                  <td className={`px-4 py-4 text-xs font-semibold ${overdue ? "text-rose-600" : "text-slate-600"}`}>{formatDue(item.plazo_limite, item.estado)}</td>
                  <td className="px-4 py-4"><GuaranteeBadge guarantee={item.garantia_lguc} /></td>
                  <td className="px-4 py-4">
                    <span className={`flex items-center gap-1 text-xs font-semibold ${needsAction ? "text-brand-700" : "text-slate-400"}`}>
                      {needsAction ? "Revisar" : "Detalle"} <ArrowUpRight size={14} />
                    </span>
                  </td>
                </tr>
              );
            })}
            {!filtered.length && <tr><td colSpan="7" className="px-5 py-12 text-center text-sm text-slate-500">No encontramos observaciones con esos filtros.</td></tr>}
          </tbody>
        </table>
      </div>
    </section>
  );
}
