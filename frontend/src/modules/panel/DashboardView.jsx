import { Activity, ArrowDownRight, ArrowUpRight, Download, FileCheck2, Gauge, ShieldAlert, Timer, TrendingUp } from "lucide-react";
import { useState } from "react";
import SemaforoBadge from "../../components/SemaforoBadge.jsx";

function MetricCard({ label, value, suffix, detail, icon: Icon, tone = "brand" }) {
  const tones = {
    brand: "bg-brand-50 text-brand-700",
    amber: "bg-amber-50 text-amber-700",
    rose: "bg-rose-50 text-rose-700",
    blue: "bg-sky-50 text-sky-700",
  };
  return (
    <article className="surface-card p-4 sm:p-5">
      <div className="flex items-start justify-between gap-2">
        <p className="text-xs font-semibold leading-5 text-slate-500 sm:text-sm">{label}</p>
        <span className={`grid h-9 w-9 shrink-0 place-items-center rounded-xl ${tones[tone]}`}><Icon size={17} /></span>
      </div>
      <p className="mt-4 text-3xl font-bold tracking-tight text-ink">{value}<span className="ml-0.5 text-base font-semibold text-slate-500">{suffix}</span></p>
      <p className="mt-1 text-xs text-slate-400">{detail}</p>
    </article>
  );
}

export default function DashboardView({ dashboard, plano, observations, onDownloadActa }) {
  const [downloading, setDownloading] = useState("");
  const risky = dashboard?.departamentos_riesgo || [];
  const departments = plano?.departamentos || [];
  const open = observations.filter((item) => item.estado !== "cerrada");
  const stages = dashboard?.por_etapa || {};
  const maxStage = Math.max(1, ...Object.values(stages));

  async function download(department) {
    setDownloading(department.id);
    try {
      await onDownloadActa(department.id, department.nombre);
    } finally {
      setDownloading("");
    }
  }

  return (
    <div className="space-y-5">
      <section className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <MetricCard label="Observaciones registradas" value={dashboard?.total_observaciones ?? observations.length} detail={`${open.length} abiertas en seguimiento`} icon={FileCheck2} tone="brand" />
        <MetricCard label="Cumplimiento de SLA" value={dashboard?.cumplimiento_sla_pct ?? "—"} suffix="%" detail="Dentro del plazo acordado" icon={Gauge} tone="blue" />
        <MetricCard label="Tiempo promedio de cierre" value={dashboard?.tiempo_promedio_cierre_horas ?? "—"} suffix=" h" detail="Observaciones cerradas" icon={Timer} tone="amber" />
        <MetricCard label="Departamentos en riesgo" value={dashboard?.departamentos_en_riesgo ?? risky.length} detail="Con observaciones vencidas o escaladas" icon={ShieldAlert} tone={risky.length ? "rose" : "brand"} />
      </section>

      <div className="grid gap-5 xl:grid-cols-[1.15fr_.85fr]">
        <section className="surface-card p-5 sm:p-6">
          <div className="flex items-start justify-between">
            <div>
              <p className="eyebrow">Entrega bajo control</p>
              <h2 className="mt-1 text-lg font-bold text-ink">Semáforo por departamento</h2>
            </div>
            <Activity size={19} className="text-brand-600" />
          </div>
          <div className="mt-5 space-y-3">
            {departments.map((department) => {
              const deptObs = observations.filter((item) => item.departamento === department.nombre || item.departamento_id === department.id);
              const status = deptObs.some((item) => item.estado === "escalada" || (item.severidad === "alta" && item.estado !== "cerrada" && new Date(item.plazo_limite) < new Date()))
                ? "rojo"
                : deptObs.some((item) => item.estado !== "cerrada")
                  ? "amarillo"
                  : "verde";
              return (
                <div key={department.id} className="flex flex-col gap-3 rounded-xl border border-slate-100 p-4 sm:flex-row sm:items-center sm:justify-between">
                  <div className="flex items-center gap-3">
                    <span className={`grid h-10 w-10 place-items-center rounded-xl ${status === "rojo" ? "bg-rose-50 text-rose-700" : status === "amarillo" ? "bg-amber-50 text-amber-700" : "bg-emerald-50 text-emerald-700"}`}>
                      {status === "rojo" ? <ShieldAlert size={18} /> : status === "amarillo" ? <Activity size={18} /> : <FileCheck2 size={18} />}
                    </span>
                    <div>
                      <p className="text-sm font-bold text-ink">{department.nombre}</p>
                      <p className="mt-0.5 text-xs text-slate-500">{deptObs.filter((item) => item.estado !== "cerrada").length} abiertas · {deptObs.filter((item) => item.estado === "cerrada").length} cerradas</p>
                    </div>
                  </div>
                  <div className="flex items-center justify-between gap-3 sm:justify-end">
                    <SemaforoBadge status={status} />
                    <button onClick={() => download(department)} disabled={downloading === department.id} className="secondary-button px-3 py-2 text-xs">
                      <Download size={14} /> {downloading === department.id ? "Preparando…" : "Acta PDF"}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
          {risky.length > 0 && (
            <div className="mt-4 flex gap-2 rounded-xl bg-rose-50 p-3 text-xs leading-5 text-rose-800">
              <ShieldAlert size={15} className="mt-0.5 shrink-0" />
              Atención: {risky.join(", ")} {risky.length === 1 ? "tiene" : "tienen"} observaciones escaladas. Requiere seguimiento de postventa.
            </div>
          )}
        </section>

        <section className="surface-card p-5 sm:p-6">
          <div className="flex items-start justify-between">
            <div>
              <p className="eyebrow">Carga operativa</p>
              <h2 className="mt-1 text-lg font-bold text-ink">Observaciones por etapa</h2>
            </div>
            <TrendingUp size={19} className="text-brand-600" />
          </div>
          <div className="mt-7 space-y-5">
            {[
              ["recepcion_interna", "Recepción interna", "bg-sky-500"],
              ["entrega", "Entrega", "bg-brand-500"],
              ["postventa", "Postventa", "bg-amber-500"],
            ].map(([key, label, color]) => (
              <div key={key}>
                <div className="mb-2 flex items-center justify-between text-xs">
                  <span className="font-semibold text-slate-600">{label}</span>
                  <span className="font-bold text-ink">{stages[key] || 0}</span>
                </div>
                <div className="h-2 overflow-hidden rounded-full bg-slate-100">
                  <div className={`h-full rounded-full ${color}`} style={{ width: `${Math.max(4, ((stages[key] || 0) / maxStage) * 100)}%` }} />
                </div>
              </div>
            ))}
          </div>
          <div className="mt-7 rounded-xl bg-slate-50 p-4">
            <p className="text-xs font-semibold text-slate-500">Subcontratistas con carga abierta</p>
            <div className="mt-3 space-y-2">
              {(dashboard?.carga_subcontratistas || []).map((item, index) => (
                <div key={item.nombre} className="flex items-center justify-between text-xs">
                  <span className="flex items-center gap-2 text-slate-600"><span className={`h-2 w-2 rounded-full ${["bg-brand-500", "bg-sky-500", "bg-amber-500", "bg-violet-500"][index % 4]}`} />{item.nombre}</span>
                  <span className="font-bold text-ink">{item.total} activas</span>
                </div>
              ))}
              {!dashboard?.carga_subcontratistas?.length && <p className="text-xs text-slate-400">Sin asignaciones activas.</p>}
            </div>
          </div>
          <p className="mt-4 flex items-center gap-1.5 text-[11px] text-slate-400"><ArrowDownRight size={13} /> Los indicadores se actualizan automáticamente.</p>
        </section>
      </div>

      <section className="surface-card flex flex-col gap-3 p-5 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div>
          <h2 className="font-bold text-ink">Actas de entrega</h2>
          <p className="mt-1 text-sm text-slate-500">Descarga el documento con trazabilidad y observaciones de cada departamento.</p>
        </div>
        <span className="flex items-center gap-2 text-xs font-medium text-slate-500"><FileCheck2 size={16} className="text-brand-600" /> Solo se descarga bajo acción humana</span>
      </section>
    </div>
  );
}
