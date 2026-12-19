import { Circle } from "lucide-react";

const config = {
  verde: { label: "Al día", styles: "text-emerald-700 bg-emerald-50", fill: "fill-emerald-500" },
  amarillo: { label: "En curso", styles: "text-amber-700 bg-amber-50", fill: "fill-amber-500" },
  rojo: { label: "En riesgo", styles: "text-rose-700 bg-rose-50", fill: "fill-rose-500" },
};

export default function SemaforoBadge({ status = "verde", compact = false }) {
  const item = config[status] || config.verde;
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-semibold ${item.styles}`}>
      <Circle size={8} className={item.fill} />
      {!compact && item.label}
    </span>
  );
}
