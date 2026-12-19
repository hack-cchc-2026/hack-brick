-- Esquema de BrickIA. Se ejecuta con search_path apuntando a ESQUEMA_BD.

create table permisos_edificacion (
  id bigint generated always as identity primary key,
  numero text not null unique,
  proyecto text not null,
  direccion text not null,
  comuna text not null,
  inmobiliaria text not null,
  inmobiliaria_rut text not null,
  recepcion_dom_numero text,
  recepcion_dom_fecha date
);

create table propietarios (
  id bigint generated always as identity primary key,
  permiso_id bigint not null references permisos_edificacion,
  nombre text not null,
  rut text not null,
  contacto text not null,
  unidad text not null,
  inscripcion_cbr_fecha date,
  unique (permiso_id, unidad)
);

create table subcontratistas (
  id bigint generated always as identity primary key,
  nombre text not null,
  especialidad text not null check (especialidad in ('ceramicas', 'puertas')),
  contacto text not null,
  capacidad int not null check (capacidad > 0),
  trabajos_terminados int not null default 0,
  trabajos_a_tiempo int not null default 0,
  rechazos int not null default 0,
  activo boolean not null default true,
  check (trabajos_a_tiempo <= trabajos_terminados)
);

create table fallas (
  id bigint generated always as identity primary key,
  folio text unique,
  permiso_id bigint not null references permisos_edificacion,
  propietario_id bigint not null references propietarios,
  recinto text not null,
  descripcion text not null default '',
  estado text not null default 'Detectado' check (estado in
    ('Detectado', 'Requiere más evidencia', 'En diagnóstico', 'En reparación', 'Cerrado conforme')),
  codigo text,
  categoria text check (categoria in ('ceramicas', 'puertas')),
  riesgo text check (riesgo in ('alto', 'medio', 'bajo')),
  severidad text check (severidad in ('critica', 'alta', 'media', 'estetica')),
  analisis_estado text not null default 'en_curso' check (analisis_estado in ('en_curso', 'listo', 'no_disponible')),
  analisis jsonb,
  subcontratista_id bigint references subcontratistas,
  rechazos_servicio int not null default 0,
  requiere_revision_manual boolean not null default false,
  fecha_reporte timestamptz not null default now(),
  plazo_solucion date,
  fecha_solucion timestamptz
);
create index on fallas (permiso_id, estado);
create index on fallas (propietario_id);
create index on fallas (subcontratista_id);

create table fallas_propietarios (
  falla_id bigint not null references fallas on delete cascade,
  propietario_id bigint not null references propietarios,
  primary key (falla_id, propietario_id)
);
create index on fallas_propietarios (propietario_id);

create table fotos (
  id bigint generated always as identity primary key,
  falla_id bigint not null references fallas on delete cascade,
  tipo text not null check (tipo in ('problema', 'despues')),
  ruta text not null,
  estado text not null default 'pendiente' check (estado in ('pendiente', 'aprobada', 'rechazada')),
  motivo_rechazo text,
  comentario text not null default '',
  comparacion jsonb,
  creada_en timestamptz not null default now()
);
create index on fotos (falla_id);

create table propuestas (
  id bigint generated always as identity primary key,
  falla_id bigint not null references fallas on delete cascade,
  subcontratista_id bigint not null references subcontratistas,
  estado text not null default 'pendiente' check (estado in ('pendiente', 'aprobada', 'rechazada')),
  puntaje int not null,
  justificacion text not null,
  plazo_sugerido date not null,
  creada_en timestamptz not null default now()
);
create index on propuestas (falla_id);

create table historial (
  id bigint generated always as identity primary key,
  falla_id bigint not null references fallas on delete cascade,
  actor text not null,
  accion text not null,
  detalle text not null default '',
  creada_en timestamptz not null default now()
);
create index on historial (falla_id);

create table alertas (
  id bigint generated always as identity primary key,
  permiso_id bigint not null references permisos_edificacion,
  umbral int not null check (umbral in (4, 6)),
  propietarios_afectados int not null,
  riesgo text not null check (riesgo in ('alto', 'medio', 'bajo')),
  creada_en timestamptz not null default now(),
  unique (permiso_id, umbral)
);

create table notificaciones (
  id bigint generated always as identity primary key,
  propietario_id bigint references propietarios, -- nulo: para el administrador
  tipo text not null,
  titulo text not null,
  mensaje text not null,
  falla_id bigint references fallas on delete cascade,
  alerta_id bigint references alertas on delete cascade,
  leida boolean not null default false,
  creada_en timestamptz not null default now()
);
create index on notificaciones (propietario_id, id desc);

create table fichas (
  id bigint generated always as identity primary key,
  falla_id bigint not null references fallas on delete cascade,
  ruta text not null,
  creada_en timestamptz not null default now()
);
create index on fichas (falla_id);

-- Solo el backend accede. RLS sin políticas bloquea cualquier otro rol.
alter table permisos_edificacion enable row level security;
alter table propietarios enable row level security;
alter table subcontratistas enable row level security;
alter table fallas enable row level security;
alter table fallas_propietarios enable row level security;
alter table fotos enable row level security;
alter table propuestas enable row level security;
alter table historial enable row level security;
alter table alertas enable row level security;
alter table notificaciones enable row level security;
alter table fichas enable row level security;
