# Esquema de Supabase de BrickIA

Columnas de cada tabla y proyecto al que pertenece. Los datos salen de `information_schema` en Supabase y coinciden con `backend/sql/01_schema_rls.sql`, `02_seed_demo.sql` y `03_auditoria_vinculacion.sql`.

## Proyectos

| Proyecto | ID | Región | Contenido |
|---|---|---|---|
| `zafiro-postgres-brickia` | `whwqwpasbkchlbbenddr` | us-east-1 | Base PostgreSQL de BrickIA: 8 tablas en `public`. |
| `esmeralda-storage-brickia` | `lrmjswhppwnrfutprpwd` | us-east-1 | Storage: bucket `brickia-evidencias`, privado. Sin tablas de la aplicación. |
| `supabase-ruby-db` | `fllzsqlvwsnukplboiil` | us-east-1 | Pausado. BrickIA no lo usa; su contenido no se revisó. |
| `jade-brickia` | `jnwbtbcrshhbqxhexjmg` | us-east-1 | Pausado. BrickIA no lo usa; su contenido no se revisó. |

Todas las tablas de `public` tienen RLS activado y no tienen políticas públicas. Solo el backend accede a ellas.

## Proyecto `zafiro-postgres-brickia` (base de datos)

### `usuarios`

| Columna | Tipo | Nulo | Default | Notas |
|---|---|---|---|---|
| `id` | uuid | No | `gen_random_uuid()` | Clave primaria. |
| `email` | text | No | | Único en la aplicación. |
| `password_hash` | text | No | | Hash bcrypt, nunca la contraseña. |
| `nombre` | text | No | | |
| `rol` | text | No | | `administrador`, `inspector`, `postventa` o `subcontratista`. |
| `especialidad` | text | Sí | | `pintura`, `cerrajeria`, `nivelacion`, `instalaciones`, `sanitaria_canerias`, `estructura` o `terminaciones`. |
| `telegram_chat_id` | text | Sí | | Único. Se asigna con `/vincular`. |
| `activo` | boolean | No | `true` | |
| `created_at` | timestamptz | No | `now()` | |
| `codigo_vinculacion_hash` | text | Sí | | Único. HMAC del código de vinculación; el código no se guarda. |
| `codigo_vinculacion_expira_at` | timestamptz | Sí | | Vence a las 24 h. |

### `edificios`

| Columna | Tipo | Nulo | Default | Notas |
|---|---|---|---|---|
| `id` | uuid | No | `gen_random_uuid()` | |
| `nombre` | text | No | | |
| `direccion` | text | No | `'Direccion simulada'` | |
| `created_at` | timestamptz | No | `now()` | |

### `pisos`

| Columna | Tipo | Nulo | Default | Notas |
|---|---|---|---|---|
| `id` | uuid | No | `gen_random_uuid()` | |
| `edificio_id` | uuid | No | | FK a `edificios.id`, con borrado en cascada. |
| `nombre` | text | No | | |
| `numero` | integer | No | | Único por edificio. |

### `departamentos`

| Columna | Tipo | Nulo | Default | Notas |
|---|---|---|---|---|
| `id` | uuid | No | `gen_random_uuid()` | |
| `piso_id` | uuid | No | | FK a `pisos.id`, con borrado en cascada. |
| `nombre` | text | No | | Único por piso. |

### `recintos`

| Columna | Tipo | Nulo | Default | Notas |
|---|---|---|---|---|
| `id` | uuid | No | `gen_random_uuid()` | |
| `departamento_id` | uuid | No | | FK a `departamentos.id`, con borrado en cascada. |
| `nombre` | text | No | | Único por departamento. |
| `plano_x` | double precision | No | | Entre 0 y 1. |
| `plano_y` | double precision | No | | Entre 0 y 1. |
| `plano_w` | double precision | No | | Mayor que 0 y, junto con `plano_x`, no supera 1. |
| `plano_h` | double precision | No | | Mayor que 0 y, junto con `plano_y`, no supera 1. |

### `observaciones`

| Columna | Tipo | Nulo | Default | Notas |
|---|---|---|---|---|
| `id` | uuid | No | `gen_random_uuid()` | |
| `recinto_id` | uuid | No | | FK a `recintos.id`, con borrado restringido. |
| `etapa` | text | No | | `recepcion_interna`, `entrega` o `postventa`. |
| `estado` | text | No | `'borrador_ia'` | `borrador_ia`, `asignada`, `pendiente_verificacion`, `rechazada`, `cerrada` o `escalada`. |
| `categoria` | text | Sí | | |
| `especialidad` | text | Sí | | |
| `severidad` | text | Sí | | `baja`, `media` o `alta`. |
| `descripcion` | text | Sí | | |
| `texto_nota` | text | Sí | | Nota escrita por el inspector. |
| `transcripcion_audio` | text | Sí | | Sin uso todavía: no hay proveedor de transcripción. |
| `garantia_lguc` | text | Sí | | `terminaciones_3a`, `instalaciones_5a` o `estructura_10a`. |
| `responsable_id` | uuid | Sí | | FK a `usuarios.id`. |
| `creado_por` | uuid | Sí | | FK a `usuarios.id`. |
| `plazo_limite` | timestamptz | Sí | | |
| `foto_antes_path` | text | Sí | | Ruta en Storage. |
| `foto_despues_path` | text | Sí | | Ruta en Storage. |
| `audio_nota_path` | text | Sí | | Ruta en Storage. |
| `comparacion_ia` | jsonb | Sí | | Resumen conservador; no decide el cierre. |
| `duplicado_de_id` | uuid | Sí | | FK a `observaciones.id`. |
| `fecha_asignacion` | timestamptz | Sí | | |
| `fecha_cierre` | timestamptz | Sí | | |
| `recordatorio_enviado_at` | timestamptz | Sí | | |
| `escalada_at` | timestamptz | Sí | | |
| `escalada_notificada_at` | timestamptz | Sí | | |
| `created_at` | timestamptz | No | `now()` | |
| `updated_at` | timestamptz | No | `now()` | |

### `historial_observaciones`

| Columna | Tipo | Nulo | Default | Notas |
|---|---|---|---|---|
| `id` | uuid | No | `gen_random_uuid()` | |
| `observacion_id` | uuid | No | | FK a `observaciones.id`, con borrado en cascada. |
| `usuario_id` | uuid | Sí | | FK a `usuarios.id`. |
| `accion` | text | No | | Por ejemplo, `propuesta_ia_creada` o `asignacion_confirmada`. |
| `detalle` | jsonb | No | `'{}'` | Antes y después de cada cambio. |
| `timestamp` | timestamptz | No | `now()` | |

### `auditoria_accesos`

| Columna | Tipo | Nulo | Default | Notas |
|---|---|---|---|---|
| `id` | uuid | No | `gen_random_uuid()` | |
| `usuario_id` | uuid | Sí | | FK a `usuarios.id`. Nulo en logins fallidos de correos que no existen. |
| `evento` | text | No | | `login_ok`, `login_fallido`, `evidencia_consultada`, `acta_descargada`, `codigo_vinculacion_generado`, `telegram_vinculado` o `telegram_desvinculado`. |
| `ip` | text | Sí | | |
| `user_agent` | text | Sí | | |
| `detalle` | jsonb | No | `'{}'` | Nunca contiene contraseñas, emails ni códigos. |
| `timestamp` | timestamptz | No | `now()` | |

### Relaciones principales

```text
edificios → pisos → departamentos → recintos → observaciones → historial_observaciones
usuarios → observaciones (responsable_id, creado_por)
usuarios → historial_observaciones (usuario_id)
usuarios → auditoria_accesos (usuario_id)
observaciones → observaciones (duplicado_de_id)
```

### Restos en este proyecto

- El bucket `brickia-evidencias` se creó también aquí por el script 01. No se usa, porque el backend usa Storage en `esmeralda-storage-brickia`. Se puede eliminar.

## Proyecto `esmeralda-storage-brickia` (Storage)

### Bucket `brickia-evidencias`

- **Acceso:** privado (`public = false`). Las fotos se entregan solo con URLs firmadas que vencen a la hora.
- **Qué almacena:** las fotos de evidencia y las notas de audio de cada observación.
  - Fotos de antes: `observaciones/{id}/antes...`.
  - Fotos de después: `observaciones/{id}/despues-{uuid}...`.
  - Fotos enviadas por Telegram: `observaciones/{id}/telegram-{file_unique_id}.jpg`.
  - Audios de nota: `observaciones/{id}/nota.{extensión}`.
- **Relación con la base:** la base guarda solo la ruta en `observaciones.foto_antes_path`, `foto_despues_path` y `audio_nota_path`. El archivo vive en Storage.
- **Tamaño máximo:** lo define `MAX_UPLOAD_SIZE_BYTES`, por defecto 10 MiB. Las imágenes aceptadas son JPEG, PNG, WebP, HEIC y HEIF; los audios, WebM, OGG, MPEG, MP4 y WAV.
- **Sin tablas:** en este proyecto no se crearon tablas de la aplicación.
