-- BrickIA schema for Supabase PostgreSQL.
-- All application tables are private: access is exclusively through the backend
-- using its database connection. No client-facing RLS policies are created.

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS usuarios (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    nombre TEXT NOT NULL,
    rol TEXT NOT NULL CHECK (rol IN ('administrador', 'inspector', 'postventa', 'subcontratista')),
    especialidad TEXT,
    telegram_chat_id TEXT UNIQUE,
    activo BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT usuarios_especialidad_check CHECK (
        especialidad IS NULL OR especialidad IN (
            'pintura', 'cerrajeria', 'nivelacion', 'instalaciones',
            'sanitaria_canerias', 'estructura', 'terminaciones'
        )
    )
);

CREATE TABLE IF NOT EXISTS edificios (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    nombre TEXT NOT NULL,
    direccion TEXT NOT NULL DEFAULT 'Direccion simulada',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS pisos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    edificio_id UUID NOT NULL REFERENCES edificios(id) ON DELETE CASCADE,
    nombre TEXT NOT NULL,
    numero INTEGER NOT NULL,
    UNIQUE (edificio_id, numero)
);

CREATE TABLE IF NOT EXISTS departamentos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    piso_id UUID NOT NULL REFERENCES pisos(id) ON DELETE CASCADE,
    nombre TEXT NOT NULL,
    UNIQUE (piso_id, nombre)
);

CREATE TABLE IF NOT EXISTS recintos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    departamento_id UUID NOT NULL REFERENCES departamentos(id) ON DELETE CASCADE,
    nombre TEXT NOT NULL,
    plano_x DOUBLE PRECISION NOT NULL CHECK (plano_x BETWEEN 0 AND 1),
    plano_y DOUBLE PRECISION NOT NULL CHECK (plano_y BETWEEN 0 AND 1),
    plano_w DOUBLE PRECISION NOT NULL CHECK (plano_w > 0 AND plano_w <= 1),
    plano_h DOUBLE PRECISION NOT NULL CHECK (plano_h > 0 AND plano_h <= 1),
    CONSTRAINT recintos_plano_x_bound_check CHECK (plano_x + plano_w <= 1),
    CONSTRAINT recintos_plano_y_bound_check CHECK (plano_y + plano_h <= 1),
    UNIQUE (departamento_id, nombre)
);

CREATE TABLE IF NOT EXISTS observaciones (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    recinto_id UUID NOT NULL REFERENCES recintos(id) ON DELETE RESTRICT,
    etapa TEXT NOT NULL CHECK (etapa IN ('recepcion_interna', 'entrega', 'postventa')),
    estado TEXT NOT NULL DEFAULT 'borrador_ia' CHECK (
        estado IN (
            'borrador_ia', 'asignada', 'pendiente_verificacion',
            'rechazada', 'cerrada', 'escalada'
        )
    ),
    categoria TEXT,
    especialidad TEXT,
    severidad TEXT CHECK (severidad IS NULL OR severidad IN ('baja', 'media', 'alta')),
    descripcion TEXT,
    texto_nota TEXT,
    transcripcion_audio TEXT,
    garantia_lguc TEXT CHECK (
        garantia_lguc IS NULL OR garantia_lguc IN (
            'terminaciones_3a', 'instalaciones_5a', 'estructura_10a'
        )
    ),
    responsable_id UUID REFERENCES usuarios(id) ON DELETE SET NULL,
    creado_por UUID REFERENCES usuarios(id) ON DELETE SET NULL,
    plazo_limite TIMESTAMPTZ,
    foto_antes_path TEXT,
    foto_despues_path TEXT,
    audio_nota_path TEXT,
    comparacion_ia JSONB,
    duplicado_de_id UUID REFERENCES observaciones(id) ON DELETE SET NULL,
    fecha_asignacion TIMESTAMPTZ,
    fecha_cierre TIMESTAMPTZ,
    recordatorio_enviado_at TIMESTAMPTZ,
    escalada_at TIMESTAMPTZ,
    escalada_notificada_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT observaciones_especialidad_check CHECK (
        especialidad IS NULL OR especialidad IN (
            'pintura', 'cerrajeria', 'nivelacion', 'instalaciones',
            'sanitaria_canerias', 'estructura', 'terminaciones'
        )
    )
);

ALTER TABLE observaciones
    ADD COLUMN IF NOT EXISTS recordatorio_enviado_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS escalada_at TIMESTAMPTZ,
    ADD COLUMN IF NOT EXISTS escalada_notificada_at TIMESTAMPTZ;

CREATE TABLE IF NOT EXISTS historial_observaciones (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    observacion_id UUID NOT NULL REFERENCES observaciones(id) ON DELETE CASCADE,
    usuario_id UUID REFERENCES usuarios(id) ON DELETE SET NULL,
    accion TEXT NOT NULL,
    detalle JSONB NOT NULL DEFAULT '{}'::JSONB,
    "timestamp" TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_pisos_edificio_id ON pisos(edificio_id);
CREATE INDEX IF NOT EXISTS ix_departamentos_piso_id ON departamentos(piso_id);
CREATE INDEX IF NOT EXISTS ix_recintos_departamento_id ON recintos(departamento_id);
CREATE INDEX IF NOT EXISTS ix_observaciones_recinto_estado ON observaciones(recinto_id, estado);
CREATE INDEX IF NOT EXISTS ix_observaciones_responsable_estado ON observaciones(responsable_id, estado);
CREATE INDEX IF NOT EXISTS ix_observaciones_plazo_estado ON observaciones(plazo_limite, estado);
CREATE INDEX IF NOT EXISTS ix_historial_observaciones_id_timestamp
    ON historial_observaciones(observacion_id, "timestamp");

ALTER TABLE usuarios ENABLE ROW LEVEL SECURITY;
ALTER TABLE edificios ENABLE ROW LEVEL SECURITY;
ALTER TABLE pisos ENABLE ROW LEVEL SECURITY;
ALTER TABLE departamentos ENABLE ROW LEVEL SECURITY;
ALTER TABLE recintos ENABLE ROW LEVEL SECURITY;
ALTER TABLE observaciones ENABLE ROW LEVEL SECURITY;
ALTER TABLE historial_observaciones ENABLE ROW LEVEL SECURITY;

-- A private bucket ensures evidence is only delivered through signed URLs.
INSERT INTO storage.buckets (id, name, public)
VALUES ('brickia-evidencias', 'brickia-evidencias', FALSE)
ON CONFLICT (id) DO UPDATE SET public = FALSE;
