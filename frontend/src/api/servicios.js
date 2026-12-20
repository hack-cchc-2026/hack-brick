import { achicar } from "./foto.js";

// Único punto de acceso al backend. El contrato está en docs/plan-demo.md.
async function pedir(ruta, opciones) {
  let respuesta;
  try {
    respuesta = await fetch(`/api${ruta}`, opciones);
  } catch {
    throw new Error("No hay conexión con el servidor.");
  }
  if (respuesta.status === 204) return null;
  const datos = await respuesta.json().catch(() => null);
  if (!respuesta.ok || datos === null) {
    const detalle = typeof datos?.detail === "string" ? datos.detail : null;
    const error = new Error(detalle ?? "El servidor no respondió bien. Inténtalo de nuevo.");
    error.codigo = respuesta.status;
    throw error;
  }
  return datos;
}

const enviar = (ruta, datos = {}, metodo = "POST") =>
  pedir(ruta, {
    method: metodo,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(datos),
  });

async function formulario({ foto, ...campos }) {
  const datos = new FormData();
  datos.append("foto", await achicar(foto), "foto.jpg");
  for (const [nombre, valor] of Object.entries(campos)) datos.append(nombre, valor);
  return { method: "POST", body: datos };
}

function consulta(filtros) {
  const parametros = new URLSearchParams();
  for (const [nombre, valor] of Object.entries(filtros)) if (valor) parametros.set(nombre, valor);
  return `?${parametros}`;
}

export const api = {
  entrar: (clave) => enviar("/acceso", { clave }),
  salud: () => pedir("/salud"),
  catalogo: () => pedir("/catalogo"),
  propietarios: () => pedir("/propietarios"),
  permisos: () => pedir("/permisos"),
  fallas: (filtros = {}) => pedir(`/fallas${consulta(filtros)}`),
  falla: (id) => pedir(`/fallas/${id}`),
  alertas: (limite) => pedir(`/alertas?limite=${limite}`),
  notificaciones: (propietario) => pedir(`/notificaciones${consulta({ propietario })}`),
  leerNotificacion: (id) => enviar(`/notificaciones/${id}/leer`),

  reportar: async (propietario, campos) => pedir(`/propietarios/${propietario}/fallas`, await formulario(campos)),
  enviarFoto: async (id, campos) => pedir(`/fallas/${id}/fotos`, await formulario(campos)),

  decidirFoto: (id, datos) => enviar(`/fallas/${id}/decision-foto`, datos),
  aprobarPropuesta: (id, plazo) => enviar(`/fallas/${id}/propuesta/aprobar`, { plazo }),
  rechazarPropuesta: (id, motivo) => enviar(`/fallas/${id}/propuesta/rechazar`, { motivo }),
  pedirSiguiente: (id) => enviar(`/fallas/${id}/propuesta/siguiente`),
  definirAfectados: (id, propietarios) => enviar(`/fallas/${id}/afectados`, { propietarios }, "PUT"),
  generarFicha: (id) => enviar(`/fallas/${id}/ficha`),
};

export const urlFoto = (id) => `/api/fotos/${id}`;
export const urlFicha = (id) => `/api/fichas/${id}`;
