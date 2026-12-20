const opciones = { timeZone: "America/Santiago" };
const dia = new Intl.DateTimeFormat("es-CL", { ...opciones, day: "numeric", month: "short", year: "numeric" });
const diaHora = new Intl.DateTimeFormat("es-CL", {
  ...opciones, day: "numeric", month: "short", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
});

// Una fecha sin hora se lee al mediodía para que la zona horaria no la mueva de día.
export const fecha = (valor) => (valor ? dia.format(new Date(valor.length === 10 ? `${valor}T12:00:00-03:00` : valor)) : "Sin definir");
export const fechaHora = (valor) => diaHora.format(new Date(valor));
export const hoy = () => new Intl.DateTimeFormat("en-CA", opciones).format(new Date());
export const contar = (n, singular, plural = `${singular}s`) => `${n} ${n === 1 ? singular : plural}`;

export const SEVERIDADES = {
  critica: "Crítica, 24 horas",
  alta: "Alta, 7 días",
  media: "Media, 15 días",
  estetica: "Estética, 30 días",
};
export const COMPARACIONES = {
  resuelto: "La falla se ve resuelta",
  persiste: "La falla parece persistir",
  no_concluyente: "La comparación no es concluyente",
};
