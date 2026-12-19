const svgPhoto = (label, sky, ground, detail) =>
  `data:image/svg+xml;charset=UTF-8,${encodeURIComponent(`
  <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 420">
    <defs><linearGradient id="g" x2="0" y2="1"><stop stop-color="${sky}"/><stop offset="1" stop-color="${ground}"/></linearGradient></defs>
    <rect width="640" height="420" fill="url(#g)"/>
    <path d="M0 318h640v102H0z" fill="#d5d0c3"/>
    <path d="M70 70h500v248H70z" fill="#f3f0e9" stroke="#b8b5ad" stroke-width="8"/>
    <path d="M105 102h250v175H105z" fill="${detail}" opacity=".72"/>
    <path d="M385 102h150v175H385z" fill="#d6e5df"/>
    <path d="M0 350h640" stroke="#b7afa0" stroke-width="5"/>
    <text x="320" y="390" font-family="Arial,sans-serif" font-size="24" text-anchor="middle" fill="#34434a">${label}</text>
  </svg>`)}`
;

const now = Date.now();
const minutesAgo = (minutes) => new Date(now - minutes * 60_000).toISOString();
const afterMinutes = (minutes) => new Date(now + minutes * 60_000).toISOString();

const beforePhoto = svgPhoto("Registro de inspección · antes", "#c5e1e9", "#f0eee7", "#d7c8b7");
const afterPhoto = svgPhoto("Evidencia de corrección · después", "#cce7dc", "#e9eee6", "#d0e0d2");
const leakPhoto = svgPhoto("Filtración bajo lavamanos", "#d3e2e8", "#e8e2d7", "#bf9c78");

const rooms401 = [
  { id: "room-401-living", nombre: "Living", coords_plano: { x: 0.04, y: 0.05, w: 0.48, h: 0.38 } },
  { id: "room-401-kitchen", nombre: "Cocina", coords_plano: { x: 0.56, y: 0.05, w: 0.38, h: 0.28 } },
  { id: "room-401-bath", nombre: "Baño principal", coords_plano: { x: 0.57, y: 0.39, w: 0.37, h: 0.2 } },
  { id: "room-401-bedroom", nombre: "Dormitorio 1", coords_plano: { x: 0.04, y: 0.49, w: 0.4, h: 0.42 } },
  { id: "room-401-terrace", nombre: "Terraza", coords_plano: { x: 0.5, y: 0.66, w: 0.44, h: 0.25 } },
];
const rooms402 = [
  { id: "room-402-living", nombre: "Living", coords_plano: { x: 0.04, y: 0.05, w: 0.48, h: 0.38 } },
  { id: "room-402-kitchen", nombre: "Cocina", coords_plano: { x: 0.56, y: 0.05, w: 0.38, h: 0.28 } },
  { id: "room-402-bath", nombre: "Baño principal", coords_plano: { x: 0.57, y: 0.39, w: 0.37, h: 0.2 } },
  { id: "room-402-bedroom", nombre: "Dormitorio 1", coords_plano: { x: 0.04, y: 0.49, w: 0.4, h: 0.42 } },
];

const seedObservations = [
  {
    id: "obs-demo-001",
    recinto_id: "room-401-living",
    departamento: "Depto 401",
    departamento_id: "dept-401",
    recinto: "Living",
    etapa: "postventa",
    estado: "pendiente_verificacion",
    categoria: "Terminación de pintura",
    especialidad: "pintura",
    severidad: "media",
    descripcion: "Retoque de pintura pendiente junto al marco de la ventana.",
    responsable: "Cuadrilla Pintura Demo",
    responsable_id: "10000000-0000-4000-8000-000000000004",
    plazo_limite: afterMinutes(35),
    created_at: minutesAgo(42),
    foto_antes_url: beforePhoto,
    foto_despues_url: afterPhoto,
    garantia_lguc: "terminaciones_3a",
    comparacion_ia: { resumen: "La zona parece corregida. Requiere aprobación del inspector.", confianza: 0.87 },
    historial: [
      { accion: "Observación creada", timestamp: minutesAgo(42), usuario: "Inspector Demo" },
      { accion: "Asignación confirmada", timestamp: minutesAgo(38), usuario: "Inspector Demo" },
      { accion: "Evidencia después recibida", timestamp: minutesAgo(4), usuario: "Cuadrilla Pintura Demo" },
    ],
  },
  {
    id: "obs-demo-002",
    recinto_id: "room-402-bath",
    departamento: "Depto 402",
    departamento_id: "dept-402",
    recinto: "Baño principal",
    etapa: "postventa",
    estado: "escalada",
    categoria: "Filtración bajo lavamanos",
    especialidad: "sanitaria_canerias",
    severidad: "alta",
    descripcion: "Se observa humedad y filtración en conexión flexible bajo lavamanos.",
    responsable: "Cuadrilla Instalaciones Demo",
    responsable_id: "10000000-0000-4000-8000-000000000006",
    plazo_limite: minutesAgo(22),
    created_at: minutesAgo(88),
    foto_antes_url: leakPhoto,
    foto_despues_url: null,
    garantia_lguc: "instalaciones_5a",
    comparacion_ia: null,
    historial: [
      { accion: "Observación creada", timestamp: minutesAgo(88), usuario: "Inspector Demo" },
      { accion: "Asignación confirmada", timestamp: minutesAgo(80), usuario: "Inspector Demo" },
      { accion: "Plazo vencido y escalamiento", timestamp: minutesAgo(22), usuario: "Monitor SLA" },
    ],
  },
  {
    id: "obs-demo-003",
    recinto_id: "room-401-kitchen",
    departamento: "Depto 401",
    departamento_id: "dept-401",
    recinto: "Cocina",
    etapa: "postventa",
    estado: "asignada",
    categoria: "Ajuste de bisagra",
    especialidad: "cerrajeria",
    severidad: "baja",
    descripcion: "Puerta de mueble superior requiere ajuste de alineación.",
    responsable: "Cuadrilla Cerrajería Demo",
    responsable_id: "10000000-0000-4000-8000-000000000005",
    plazo_limite: afterMinutes(75),
    created_at: minutesAgo(18),
    foto_antes_url: beforePhoto,
    foto_despues_url: null,
    garantia_lguc: "terminaciones_3a",
    comparacion_ia: null,
    historial: [{ accion: "Asignación confirmada", timestamp: minutesAgo(18), usuario: "Inspector Demo" }],
  },
  {
    id: "obs-demo-004",
    recinto_id: "room-402-living",
    departamento: "Depto 402",
    departamento_id: "dept-402",
    recinto: "Living",
    etapa: "postventa",
    estado: "borrador_ia",
    categoria: "Terminación de pintura",
    especialidad: "pintura",
    severidad: "media",
    descripcion: "Pequeña marca en muro junto al acceso. Confirmar clasificación y responsable.",
    responsable: "Cuadrilla Pintura Demo",
    responsable_id: "10000000-0000-4000-8000-000000000004",
    plazo_limite: afterMinutes(120),
    created_at: minutesAgo(9),
    foto_antes_url: beforePhoto,
    foto_despues_url: null,
    garantia_lguc: "terminaciones_3a",
    comparacion_ia: null,
    historial: [{ accion: "Propuesta IA creada", timestamp: minutesAgo(9), usuario: "BrickIA" }],
  },
  {
    id: "obs-demo-005",
    recinto_id: "room-401-bedroom",
    departamento: "Depto 401",
    departamento_id: "dept-401",
    recinto: "Dormitorio 1",
    etapa: "postventa",
    estado: "cerrada",
    categoria: "Nivelación de piso",
    especialidad: "nivelacion",
    severidad: "baja",
    descripcion: "Ajuste localizado de nivelación en encuentro de piso.",
    responsable: "Cuadrilla Terminaciones Demo",
    responsable_id: "10000000-0000-4000-8000-000000000007",
    plazo_limite: minutesAgo(30),
    created_at: minutesAgo(180),
    foto_antes_url: beforePhoto,
    foto_despues_url: afterPhoto,
    garantia_lguc: "terminaciones_3a",
    comparacion_ia: { resumen: "Evidencia recibida; cierre aprobado por inspector.", confianza: 0.91 },
    historial: [{ accion: "Cierre aprobado por inspector", timestamp: minutesAgo(30), usuario: "Inspector Demo" }],
  },
];

let observations = structuredClone(seedObservations);
let nextId = 6;

const wait = (ms = 180) => new Promise((resolve) => setTimeout(resolve, ms));
const isOpen = (item) => !["cerrada"].includes(item.estado);
const isOverdue = (item) =>
  isOpen(item) && item.plazo_limite && new Date(item.plazo_limite).getTime() < Date.now();

function getRoomStatus(roomId) {
  const issues = observations.filter((item) => item.recinto_id === roomId);
  if (issues.some((item) => item.estado === "escalada" || (item.severidad === "alta" && isOverdue(item)))) {
    return "rojo";
  }
  if (issues.some(isOpen)) return "amarillo";
  return "verde";
}

function decoratePlan(rooms, departmentName, departmentId) {
  return rooms.map((room) => {
    const issues = observations.filter((item) => item.recinto_id === room.id);
    return {
      ...room,
      departamento: departmentName,
      departamento_id: departmentId,
      semaforo: getRoomStatus(room.id),
      observaciones_abiertas: issues.filter(isOpen).length,
      observaciones_vencidas: issues.filter(isOverdue).length,
    };
  });
}

export async function mockLogin(email, password) {
  await wait();
  if (password !== "BrickIA-Demo-2026!") {
    throw new Error("Correo o contraseña incorrectos. Usa la clave demo indicada.");
  }
  const local = email.split("@")[0].toLowerCase();
  const role = local.includes("admin")
    ? "administrador"
    : local.includes("postventa")
      ? "postventa"
      : "inspector";
  return {
    access_token: `mock.${role}.${Date.now()}`,
    token_type: "bearer",
    usuario: {
      id: `demo-${role}`,
      nombre: role === "administrador" ? "Admin Demo" : role === "postventa" ? "Postventa Demo" : "Inspector Demo",
      rol: role,
    },
  };
}

export async function mockGetPlano(piso = "piso-4") {
  await wait(100);
  return {
    piso: piso === "4" ? "Piso 4" : "Piso 4",
    departamentos: [
      { id: "dept-401", nombre: "Depto 401", recintos: decoratePlan(rooms401, "Depto 401", "dept-401") },
      { id: "dept-402", nombre: "Depto 402", recintos: decoratePlan(rooms402, "Depto 402", "dept-402") },
    ],
  };
}

export async function mockGetObservaciones(filters = {}) {
  await wait(100);
  return observations
    .filter((item) => !filters.estado || item.estado === filters.estado)
    .filter((item) => !filters.departamento || item.departamento === filters.departamento)
    .filter((item) => !filters.especialidad || item.especialidad === filters.especialidad)
    .filter((item) => !filters.etapa || item.etapa === filters.etapa)
    .map((item) => ({ ...item, historial: [...(item.historial || [])] }));
}

export async function mockGetObservacion(id) {
  await wait(80);
  const item = observations.find((observation) => observation.id === id);
  if (!item) throw new Error("No se encontró la observación.");
  return { ...item, historial: [...(item.historial || [])] };
}

export async function mockAnalyzeObservation({ recintoId, etapa, fotoAntes, textoNota }) {
  await wait(550);
  const room = [...rooms401, ...rooms402].find((item) => item.id === recintoId);
  const roomDepartment = recintoId.includes("402") ? "Depto 402" : "Depto 401";
  const observation = {
    id: `obs-demo-${String(nextId++).padStart(3, "0")}`,
    recinto_id: recintoId,
    departamento: roomDepartment,
    departamento_id: recintoId.includes("402") ? "dept-402" : "dept-401",
    recinto: room?.nombre || "Recinto",
    etapa,
    estado: "borrador_ia",
    categoria: textoNota?.toLowerCase().includes("filtr") ? "Posible filtración" : "Terminación de pintura",
    especialidad: textoNota?.toLowerCase().includes("filtr") ? "sanitaria_canerias" : "pintura",
    severidad: textoNota?.toLowerCase().includes("filtr") ? "alta" : "media",
    descripcion: textoNota || "Se detecta un detalle de terminación que requiere revisión.",
    responsable: textoNota?.toLowerCase().includes("filtr") ? "Cuadrilla Instalaciones Demo" : "Cuadrilla Pintura Demo",
    responsable_id: textoNota?.toLowerCase().includes("filtr")
      ? "10000000-0000-4000-8000-000000000006"
      : "10000000-0000-4000-8000-000000000004",
    plazo_sugerido_seg: textoNota?.toLowerCase().includes("filtr") ? 60 : 120,
    plazo_limite: afterMinutes(60),
    created_at: new Date().toISOString(),
    foto_antes_url: fotoAntes || beforePhoto,
    foto_despues_url: null,
    garantia_lguc: textoNota?.toLowerCase().includes("filtr") ? "instalaciones_5a" : "terminaciones_3a",
    comparacion_ia: null,
    duplicado_de_id: observations.find(
      (item) => item.recinto_id === recintoId && isOpen(item),
    )?.id || null,
    historial: [{ accion: "Propuesta IA creada", timestamp: new Date().toISOString(), usuario: "BrickIA" }],
  };
  observations.unshift(observation);
  return { ...observation, propuesta_ia: true };
}

export async function mockConfirmAsignacion(id, changes) {
  await wait(300);
  const item = observations.find((observation) => observation.id === id);
  if (!item) throw new Error("No se encontró la observación.");
  Object.assign(item, changes, {
    estado: "asignada",
    plazo_limite: changes.plazo_limite_seg
      ? new Date(Date.now() + changes.plazo_limite_seg * 1000).toISOString()
      : item.plazo_limite,
    historial: [
      ...(item.historial || []),
      { accion: "Asignación confirmada", timestamp: new Date().toISOString(), usuario: "Inspector Demo" },
    ],
  });
  delete item.plazo_limite_seg;
  return { ...item, notificacion: "simulada" };
}

export async function mockVerificar(id, { aprobado, comentario }) {
  await wait(300);
  const item = observations.find((observation) => observation.id === id);
  if (!item) throw new Error("No se encontró la observación.");
  item.estado = aprobado ? "cerrada" : "rechazada";
  item.fecha_cierre = aprobado ? new Date().toISOString() : null;
  if (comentario) item.comentario_rechazo = comentario;
  item.historial = [
    ...(item.historial || []),
    {
      accion: aprobado ? "Cierre aprobado por inspector" : "Evidencia rechazada",
      detalle: comentario || "",
      timestamp: new Date().toISOString(),
      usuario: "Inspector Demo",
    },
  ];
  return { ...item, notificacion: aprobado ? "no_requerida" : "simulada" };
}

export async function mockEnviarEvidencia(id, fotoDespues) {
  await wait(350);
  const item = observations.find((observation) => observation.id === id);
  if (!item) throw new Error("No se encontró la observación.");
  item.foto_despues_url = fotoDespues || afterPhoto;
  item.estado = "pendiente_verificacion";
  item.comparacion_ia = {
    resumen: "La evidencia fue recibida. Revisa ambas imágenes lado a lado antes de aprobar.",
    confianza: 0.84,
  };
  item.historial = [
    ...(item.historial || []),
    { accion: "Evidencia después recibida", timestamp: new Date().toISOString(), usuario: item.responsable },
  ];
  return { ...item };
}

export async function mockGetDashboard() {
  await wait(100);
  const open = observations.filter(isOpen);
  const closed = observations.filter((item) => item.estado === "cerrada");
  const stages = observations.reduce(
    (counts, item) => ({ ...counts, [item.etapa]: (counts[item.etapa] || 0) + 1 }),
    {},
  );
  const riskyDepartments = ["Depto 401", "Depto 402"].filter((department) =>
    observations.some(
      (item) =>
        item.departamento === department &&
        (item.estado === "escalada" || (item.severidad === "alta" && isOverdue(item))),
    ),
  );
  return {
    total_observaciones: observations.length,
    cumplimiento_sla_pct: observations.length
      ? Math.round((observations.filter((item) => !isOverdue(item)).length / observations.length) * 100)
      : 100,
    tiempo_promedio_cierre_horas: 3.4,
    departamentos_en_riesgo: riskyDepartments.length,
    departamentos_riesgo: riskyDepartments,
    abiertas: open.length,
    cerradas: closed.length,
    por_etapa: stages,
    carga_subcontratistas: [
      { nombre: "Pintura", total: observations.filter((item) => item.especialidad === "pintura" && isOpen(item)).length },
      { nombre: "Instalaciones", total: observations.filter((item) => ["instalaciones", "sanitaria_canerias"].includes(item.especialidad) && isOpen(item)).length },
      { nombre: "Cerrajería", total: observations.filter((item) => item.especialidad === "cerrajeria" && isOpen(item)).length },
      { nombre: "Terminaciones", total: observations.filter((item) => ["terminaciones", "nivelacion"].includes(item.especialidad) && isOpen(item)).length },
    ],
  };
}

export async function mockGetActa(department) {
  await wait(450);
  const departmentName = department === "dept-402" || department.endsWith("0002")
    ? "Depto 402"
    : "Depto 401";
  const rows = observations
    .filter((item) => item.departamento === departmentName)
    .map((item) => `${item.estado.toUpperCase()} | ${item.recinto} | ${item.categoria}`);
  const lines = [
    "BRICKIA - ACTA DEMO DE ENTREGA",
    `Edificio Demo Sur | ${departmentName} | ${new Date().toLocaleDateString("es-CL")}`,
    "",
    "Observaciones y trazabilidad",
    ...(rows.length ? rows : ["Sin observaciones registradas."]),
    "",
    "Garantias Art. 18 LGUC: estructura 10 anos; instalaciones 5 anos; terminaciones 3 anos.",
    "Manual: ventilar para evitar condensacion y revisar periodicamente flexibles sanitarios.",
    "",
    "Documento de demostracion. La firma y aprobacion corresponden a una persona.",
  ];
  const escapePdf = (text) =>
    text.normalize("NFD").replace(/[\u0300-\u036f]/g, "").replace(/[^\x20-\x7E]/g, "").replace(/([\\()])/g, "\\$1");
  const commands = lines.map((line, index) =>
    `(${escapePdf(line).slice(0, 100)}) Tj 0 -${index === 0 ? 24 : 17} Td`,
  ).join("\n");
  const stream = `BT /F1 14 Tf 48 790 Td\n${commands}\nET`;
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 842] /Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
    "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    `<< /Length ${new TextEncoder().encode(stream).length} >>\nstream\n${stream}\nendstream`,
  ];
  let pdf = "%PDF-1.4\n";
  const offsets = [0];
  for (const [index, object] of objects.entries()) {
    offsets.push(new TextEncoder().encode(pdf).length);
    pdf += `${index + 1} 0 obj\n${object}\nendobj\n`;
  }
  const xrefOffset = new TextEncoder().encode(pdf).length;
  pdf += `xref\n0 ${objects.length + 1}\n0000000000 65535 f \n`;
  for (const offset of offsets.slice(1)) {
    pdf += `${String(offset).padStart(10, "0")} 00000 n \n`;
  }
  pdf += `trailer\n<< /Size ${objects.length + 1} /Root 1 0 R >>\nstartxref\n${xrefOffset}\n%%EOF`;
  return new Blob([pdf], { type: "application/pdf" });
}
