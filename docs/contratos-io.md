# BrickIA — Contratos de entrada y salida

**Versión:** 1.1 · **Base URL local:** `/api` · **Formato:** JSON UTF-8, UUID como string y fechas ISO 8601.

## 1. Backend

### 1.1 Entradas

Todas las rutas `/api` requieren `Authorization: Bearer <JWT>`, excepto `POST /api/auth/login`. `GET /health` es público y está fuera de `/api`. Los roles web son `administrador`, `inspector` y `postventa`.

#### Entradas HTTP

| Método y ruta | Acceso | Parámetros o cuerpo |
|---|---|---|
| `POST /api/auth/login` | Público | JSON: `{"email":"inspector@brickia.demo","password":"..."}`. |
| `GET /api/plano/{piso_id}` | JWT; cualquier rol web | `piso_id` UUID en la ruta. |
| `POST /api/observaciones/analizar` | `administrador`, `inspector` | `multipart/form-data`: `recinto_id` UUID, `etapa=postventa`, `foto_antes` requerida, `audio_nota` y `texto_nota` opcionales (`texto_nota`: máximo 5000 caracteres). |
| `PATCH /api/observaciones/{id}/confirmar-asignacion` | `inspector` | JSON: `categoria` (1–120 caracteres), `severidad` (`baja`, `media`, `alta`), `responsable_id` UUID, `plazo_limite_seg` (1–31.536.000) y `descripcion` (1–5000 caracteres). |
| `PATCH /api/observaciones/{id}/editar-asignacion` | `inspector` | Mismo cuerpo que `confirmar-asignacion`. Solo en estado `asignada` o `escalada`; no cambia el estado. |
| `POST /api/usuarios/{usuario_id}/codigo-telegram` | `administrador` | Sin cuerpo. Solo para subcontratistas activos. Genera un código de vinculación de un solo uso. |
| `POST /api/usuarios/{usuario_id}/desvincular-telegram` | `administrador` | Sin cuerpo. Solo para subcontratistas activos. Quita el `telegram_chat_id`. |
| `GET /api/observaciones` | JWT; cualquier rol web | Query opcional: `estado`, `departamento` (nombre exacto), `especialidad`, `etapa`, `limit` (1–500; default 100) y `offset` (default 0). |
| `GET /api/observaciones/{id}` | JWT; cualquier rol web | `id` UUID en la ruta. |
| `PATCH /api/observaciones/{id}/verificar` | `inspector` | JSON: `{"aprobado":true,"comentario":null}`. Si se rechaza (`aprobado=false`), `comentario` no vacío es obligatorio (máximo 2000 caracteres). |
| `POST /api/observaciones/{id}/evidencia-despues` | `administrador`, `inspector`, `postventa` | `multipart/form-data`: `foto_despues` requerida. |
| `GET /api/dashboard/kpis` | JWT; cualquier rol web | Sin parámetros. |
| `GET /api/actas/{departamento_id}` | JWT; cualquier rol web | `departamento_id` UUID en la ruta. |
| `GET /health` | Público | Sin parámetros. |

#### Archivos y entradas externas

- Fotos: JPEG, PNG, WebP, HEIC o HEIF. Audio: WebM, OGG, MPEG, MP4 o WAV. El máximo por archivo se configura con `MAX_UPLOAD_SIZE_BYTES` (default 10 MiB). Foto vacía da `400`; tipo no permitido, `415`; exceso de tamaño, `413`.
- Telegram recibe por Long Polling el comando `/evidencia <UUID>` y luego una foto. El chat debe corresponder a un subcontratista activo asignado a esa observación; se aceptan estados `asignada`, `rechazada` o `escalada`.

### 1.2 Salidas

#### Respuestas HTTP

| Método y ruta | Código / formato | Campos principales |
|---|---|---|
| `POST /api/auth/login` | `200`, JSON | `access_token`, `token_type` (`bearer`) y `usuario` (`id`, `nombre`, `rol`). |
| `GET /api/plano/{piso_id}` | `200`, JSON | `{id,nombre,departamentos:[{id,nombre,semaforo,observaciones_abiertas,observaciones_vencidas,recintos:[{id,nombre,coords_plano:{x,y,w,h},semaforo,observaciones_abiertas,observaciones_vencidas}]}]}`. Coordenadas float; el seed las normaliza entre 0 y 1. |
| `POST /api/observaciones/analizar` | `201`, JSON | Propuesta más `id`, ubicación, `etapa`, `estado=borrador_ia`, responsable sugerido, plazo, garantía y `foto_antes_url`. |
| `PATCH /api/observaciones/{id}/confirmar-asignacion` | `200`, JSON | `{"id":"UUID","estado":"asignada","notificacion":"..."}`. Notificación: `enviada`, `error`, `no_configurado` o `destinatario_sin_chat_id`. |
| `PATCH /api/observaciones/{id}/editar-asignacion` | `200`, JSON | `{"id":"UUID","estado":"asignada|escalada","cambios":["categoria","responsable_id",...],"notificacion":"..."}`. Si no hay cambios reales, `cambios` es `[]` y `notificacion` es `no_requerida`. Un cambio de plazo menor a 1 minuto no cuenta como cambio. |
| `POST /api/usuarios/{usuario_id}/codigo-telegram` | `200`, JSON | `{"usuario_id":"UUID","codigo":"ABCD2345","expira_at":"ISO 8601"}`. El código se muestra una sola vez y vence a las 24 h. |
| `POST /api/usuarios/{usuario_id}/desvincular-telegram` | `200`, JSON | `{"usuario_id":"UUID","telegram_vinculado":false}`. |
| `GET /api/observaciones` | `200`, JSON | `{items:[observación resumida],total,limit,offset}`. Cada elemento contiene IDs, departamento/recinto, etapa/estado, clasificación, severidad, descripción, responsable, plazo, garantía y `created_at`; orden descendente por creación. |
| `GET /api/observaciones/{id}` | `200`, JSON | Observación resumida más notas, URLs firmadas, `comparacion_ia`, duplicado, fechas e `historial` cronológico. |
| `PATCH /api/observaciones/{id}/verificar` | `200`, JSON | `{"id":"UUID","estado":"cerrada|rechazada","notificacion":"..."}`. |
| `POST /api/observaciones/{id}/evidencia-despues` | `200`, JSON | `{"id":"UUID","estado":"pendiente_verificacion","comparacion_ia":{"resumen":"...","confianza":null,"requiere_revision_humana":true}}`. |
| `GET /api/dashboard/kpis` | `200`, JSON | `total_observaciones`, `cumplimiento_sla_pct`, `tiempo_promedio_cierre_horas`, `departamentos_en_riesgo`, `departamentos_riesgo`, `por_etapa` y `carga_subcontratistas`. |
| `GET /api/actas/{departamento_id}` | `200`, PDF | `application/pdf`, adjunto mediante `Content-Disposition`. |
| `GET /health` | `200`, JSON | `{"status":"ok"}`. Es una comprobación HTTP, no una prueba de conexión a la base de datos. |

Ejemplo de respuesta de análisis:

```json
{
  "id": "UUID",
  "recinto_id": "UUID",
  "departamento_id": "UUID",
  "departamento": "Depto 401",
  "recinto": "Cocina",
  "etapa": "postventa",
  "estado": "borrador_ia",
  "categoria": "Filtración sanitaria",
  "especialidad": "sanitaria_canerias",
  "severidad": "alta",
  "descripcion": "Humedad en conexión sanitaria",
  "responsable_sugerido_id": "UUID",
  "responsable_sugerido": "Cuadrilla Instalaciones Demo",
  "plazo_sugerido_seg": 60,
  "garantia_lguc": "instalaciones_5a",
  "duplicado_de_id": null,
  "nota_transcripcion": null,
  "modo": "mock",
  "responsable_id": "UUID",
  "responsable": "Cuadrilla Instalaciones Demo",
  "plazo_limite": "2026-12-19T00:00:00Z",
  "created_at": "2026-12-18T23:59:00Z",
  "foto_antes_url": "https://..."
}
```

#### Errores HTTP

- `400`: foto vacía; `401`: token ausente o inválido; `403`: rol insuficiente.
- `404`: piso, recinto, observación o departamento inexistente; `409`: transición de estado no permitida.
- `413`: archivo supera el límite; `415`: tipo no aceptado; `422`: datos inválidos, rechazo sin comentario o etapa distinta a postventa.
- `503`: `USE_MOCK_AI=false` sin proveedor de IA configurado.

#### Otras salidas del backend

- URLs firmadas de Storage para evidencias, con expiración actual de una hora; no son enlaces permanentes.
- Comando `/vincular CODIGO` en chat privado de Telegram: vincula el chat a un subcontratista activo con un código vigente de 24 h y de un solo uso. Respuestas genéricas si el código es inválido, vencido o el chat ya pertenece a otra cuenta.
- Auditoría de accesos (`auditoria_accesos`): se registran `login_ok`, `login_fallido`, `evidencia_consultada` (al entregar URLs firmadas), `acta_descargada`, `codigo_vinculacion_generado`, `telegram_desvinculado` y `telegram_vinculado`. El email intentado y los códigos nunca se guardan.
- Telegram envía asignaciones, recordatorios y escalamientos si hay token y destinatarios configurados. Al recibir evidencia, responde confirmando recepción, cambia la observación a `pendiente_verificacion` y registra el evento en historial. Los errores de notificación se registran; no convierten una entrega fallida en exitosa.

## 2. Frontend

### 2.1 Entradas

#### Entradas de usuario

| Pantalla/acción | Datos ingresados |
|---|---|
| Login | Email y contraseña; en modo mock hay acceso demo por rol. |
| Captura en plano | Recinto, foto antes requerida, texto y audio opcionales. La etapa es fija: `postventa`. |
| Confirmación | Categoría, severidad, responsable, plazo en segundos y descripción propuestos/editados por el inspector. |
| Verificación | Decisión de aprobar/rechazar y comentario obligatorio para rechazo. |
| Evidencia | Foto después seleccionada por usuario autorizado. |
| Lista/panel | Filtros por estado, departamento, especialidad y etapa; búsqueda local. |
| Acta | Acción de descarga para un departamento. |

#### Entradas del sistema y configuración

- Respuestas JSON/PDF de los servicios backend; el token JWT guardado en `localStorage` se adjunta como Bearer. Un `401` limpia la sesión.
- `VITE_USE_MOCKS=true` (default) usa datos en memoria; `false` realiza solicitudes HTTP reales. Los mocks no prueban backend, Storage ni Telegram.
- `VITE_API_URL` configura el destino del proxy de desarrollo (default `http://localhost:8000`). El navegador llama rutas relativas `/api/...`; el proxy de Vite reenvía esas solicitudes.

### 2.2 Salidas

#### Solicitudes enviadas al backend

| Acción | Salida / petición |
|---|---|
| Login | `POST /api/auth/login`, JSON `{email,password}`. Guarda `access_token` y usuario/rol al autenticar correctamente. |
| Consultar plano | `GET /api/plano/{piso_id}`. |
| Capturar observación | `POST /api/observaciones/analizar`, multipart con `recinto_id`, `etapa`, `foto_antes` y notas opcionales. |
| Confirmar asignación | `PATCH /api/observaciones/{id}/confirmar-asignacion`, JSON con categoría, severidad, responsable, plazo y descripción. |
| Listar/ver detalle | `GET /api/observaciones` con filtros y `GET /api/observaciones/{id}`. |
| Verificar/evidencia | `PATCH /api/observaciones/{id}/verificar` con decisión/comentario; `POST /api/observaciones/{id}/evidencia-despues` con `foto_despues`. |
| Panel/acta | `GET /api/dashboard/kpis`; `GET /api/actas/{departamento_id}` para recibir el PDF. |

El cliente centralizado adjunta el Bearer y maneja respuestas HTTP; el frontend no contiene SDK ni claves de Supabase.

#### Salidas visibles

- Presenta plano, observaciones, estados, semáforos, garantías, KPI e historial; etiqueta las propuestas de BrickIA y exige acción humana para asignar o cerrar.
- Muestra confirmación o error de las acciones. En modo mock, la notificación Telegram es simulada y no envía mensajes reales.
- Actualiza datos cada 5 segundos; pausa el polling mientras un modal está abierto.
- Descarga el acta recibida como `Blob` PDF en el navegador.
