import { ShieldCheck } from "lucide-react";

const labels = {
  terminaciones_3a: "Terminaciones · 3 años",
  instalaciones_5a: "Instalaciones · 5 años",
  estructura_10a: "Estructura · 10 años",
};

export default function GuaranteeBadge({ guarantee }) {
  if (!guarantee) return null;
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full bg-sky-50 px-2.5 py-1 text-xs font-medium text-sky-800">
      <ShieldCheck size={13} />
      {labels[guarantee] || guarantee}
    </span>
  );
}
