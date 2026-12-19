-- BrickIA: auditoría de accesos (RNF-08) y vinculación de Telegram por código (RF-01).
-- Aplicar después de 01_schema_rls.sql. Es idempotente.

ALTER TABLE usuarios
    ADD COLUMN IF NOT EXISTS codigo_vinculacion_hash TEXT UNIQUE,
    ADD COLUMN IF NOT EXISTS codigo_vinculacion_expira_at TIMESTAMPTZ;

CREATE TABLE IF NOT EXISTS auditoria_accesos (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    usuario_id UUID REFERENCES usuarios(id) ON DELETE SET NULL,
    evento TEXT NOT NULL,
    ip TEXT,
    user_agent TEXT,
    detalle JSONB NOT NULL DEFAULT '{}'::JSONB,
    "timestamp" TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_auditoria_accesos_usuario_timestamp
    ON auditoria_accesos(usuario_id, "timestamp");
CREATE INDEX IF NOT EXISTS ix_auditoria_accesos_evento ON auditoria_accesos(evento);

-- Igual que el resto de tablas: acceso solo desde el backend, sin políticas públicas.
ALTER TABLE auditoria_accesos ENABLE ROW LEVEL SECURITY;
