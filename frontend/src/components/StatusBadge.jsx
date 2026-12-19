const labels = {
  borrador_ia: "Borrador IA",
  asignada: "Asignada",
  pendiente_verificacion: "Por verificar",
  rechazada: "Rechazada",
  cerrada: "Cerrada",
  escalada: "Escalada",
};

const classes = {
  borrador_ia: "badge-slate",
  asignada: "badge-blue",
  pendiente_verificacion: "badge-amber",
  rechazada: "badge-rose",
  cerrada: "badge-green",
  escalada: "badge-red",
};

export default function StatusBadge({ status }) {
  return <span className={`badge ${classes[status] || "badge-slate"}`}>{labels[status] || status}</span>;
}
