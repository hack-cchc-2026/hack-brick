# BrickIA — Contratos de entrada y salida

**Versión:** 1.0 · **Base URL local:** `/api` · **Formato general:** JSON UTF-8; UUID como string y fechas ISO 8601.

## Backend: HTTP

Todas las rutas `/api` requieren `Authorization: Bearer <JWT>`, excepto `POST /api/auth/login`. `GET /health` está fuera de `/api` y no requiere token. El login habilita los roles web `administrador`, `inspector` y `postventa`.

| Método y ruta | Acceso | Entrada | Salida |
|---|---|---|---|
| `POST /api/auth/login` | Público | JSON: `{"email":"inspector@brickia.demo","password":"..."}` | `{"access_token":"...","token_type":"bearer","usuario":{"id":"UUID","nombre":"...","rol":"inspector"}}` |
| `GET /api/plano/{piso_id}` | JWT; cualquier rol web | UUID del piso en la ruta | `{id,nombre,departamentos:[{id,nombre,semaforo,observaciones_abiertas,observaciones_vencidas,recintos:[{id,nombre,coords_plano:{x,y,w,h},semaforo,observaciones_abiertas,observaciones_vencidas}]}]}`. Coordenadas son floats; el seed usa valores normalizados entre 0 y 1. |
| `POST /api/observaciones/analizar` | `administrador`, `inspector` | `multipart/form-data`: `recinto_id` UUID, `etapa=postventa`, `foto_antes` obligatoria, `audio_nota` y `texto_nota` opcionales (`texto_nota` máx. 5000 caracteres). | `201`; propuesta más `id`, ubicación, estado `borrador_ia`, responsable sugerido, plazo, garantía y `foto_antes_url`. |
| `PATCH /api/observaciones/{id}/confirmar-asignacion` | `inspector` | JSON: `categoria` (1–120 caracteres), `severidad` (`baja/media/alta`), `responsable_id` UUID, `plazo_limite_seg` (1–31.536.000), `descripcion` (1–5000 caracteres). | `{"id":"UUID","estado":"asignada","notificacion":"..."}`. La API puede responder `enviada`, `error`, `no_configurado` o `destinatario_sin_chat_id`. |
| `GET /api/observaciones` | JWT; cualquier rol web | Query opcional: `estado`, `departamento` (nombre exacto), `especialidad`, `etapa`, `limit` (1–500; default 100), `offset` (default 0). | `{items:[{id,recinto_id,departamento_id,departamento,recinto,etapa,estado,categoria,especialidad,severidad,descripcion,responsable_id,responsable,plazo_limite,garantia_lguc,created_at}],total,limit,offset}`. Orden descendente por creación. |
| `GET /api/observaciones/{id}` | JWT; cualquier rol web | ID UUID en la ruta | Observación resumida más `texto_nota`, `transcripcion_audio`, URLs firmadas `foto_antes_url`/`foto_despues_url`, `comparacion_ia`, `duplicado_de_id`, fechas de asignación/cierre e `historial` cronológico. |
| `PATCH /api/observaciones/{id}/verificar` | `inspector` | JSON: `{"aprobado":true,"comentario":null}`. Si `aprobado=false`, comentario no vacío obligatorio (máx. 2000 caracteres). | `{"id":"UUID","estado":"cerrada|rechazada","notificacion":"..."}`. |
| `POST /api/observaciones/{id}/evidencia-despues` | `administrador`, `inspector`, `postventa` | `multipart/form-data`: `foto_despues` obligatoria. | `{"id":"UUID","estado":"pendiente_verificacion","comparacion_ia":{"resumen":"...","confianza":null,"requiere_revision_humana":true}}`. |
| `GET /api/dashboard/kpis` | JWT; cualquier rol web | Sin parámetros. | `{total_observaciones,cumplimiento_sla_pct,tiempo_promedio_cierre_horas,departamentos_en_riesgo,departamentos_riesgo,por_etapa,carga_subcontratistas:[{nombre,total}]}`. |
| `GET /api/actas/{departamento_id}` | JWT; cualquier rol web | UUID del departamento. | PDF descargable (`application/pdf`) con `Content-Disposition` de adjunto. |
| `GET /health` | Público | Sin entrada. | `{"status":"ok"}`. |

### Ejemplo de respuesta de análisis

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
  "responsable_id": "UUID",
  "responsable": "Cuadrilla Instalaciones Demo",
  "plazo_sugerido_seg": 60,
  "plazo_limite": "2026-12-19T00:00:00Z",
  "garantia_lguc": "instalaciones_5a",
  "duplicado_de_id": null,
  "nota_transcripcion": null,
  "modo": "mock",
  "created_at": "2026-12-18T23:59:00Z",
  "foto_antes_url": "https://..."
}
```

### Validación y errores

- `401`: token ausente o inválido; `403`: rol insuficiente.
- `404`: piso, recinto, observación o departamento inexistente.
- `409`: transición de estado no permitida.
- `400`: foto obligatoria vacía.
- `413` / `415`: archivo supera el límite configurado o tipo no aceptado.
- `422`: campos inválidos; por ejemplo, rechazo sin comentario o etapa distinta a postventa.
- `503`: `USE_MOCK_AI=false` sin proveedor de IA configurado.
- Fotos admitidas: JPEG, PNG, WebP y HEIC/HEIF; audio: WebM, OGG, MPEG, MP4 o WAV. Máximo por archivo configurable (`MAX_UPLOAD_SIZE_BYTES`, default 10 MiB).
- Una URL firmada de Storage expira según configuración del servicio (actualmente una hora); no debe guardarse como URL permanente.

## Backend: Telegram

- Entrada: Long Polling, comando `/evidencia <UUID>` seguido de una foto. El chat debe estar asociado a un subcontratista activo y a la observación asignada.
- Salida: mensaje de recepción; la observación pasa a `pendiente_verificacion` y el historial identifica el evento Telegram.
- Asignaciones, recordatorios y escalamientos generan mensajes solo si hay token y `telegram_chat_id` configurados.

## Frontend: entradas y salidas

| Pantalla/acción | Entrada del usuario | Salida visible o enviada |
|---|---|---|
| Login | Email y contraseña; acceso demo por rol cuando está activo el mock. | Usuario/rol autenticado; conserva JWT en `localStorage`. En 401 elimina el token y solicita nueva autenticación. |
| Captura en plano | Recinto, foto antes obligatoria, texto y audio opcionales. Etapa fija `postventa`. | Envía multipart a análisis; muestra propuesta BrickIA pendiente de revisión humana. |
| Confirmación | Edita categoría, severidad, responsable, plazo en segundos y descripción. | Envía JSON para confirmar; informa el resultado de Telegram. En mocks, la notificación es simulada y no envía mensajes reales. |
| Verificación | Compara fotos; inspector aprueba o rechaza. Rechazo exige comentario. | Envía JSON de decisión; muestra cierre humano o reenvío para corrección. |
| Evidencia | Selecciona foto después desde el detalle; el bot también puede recibirla. | Envía multipart; actualiza estado e indica que requiere verificación. |
| Lista y panel | Filtros por estado, departamento, especialidad y etapa; búsqueda local. | Tabla, KPI, semáforos y carga por responsable. Polling cada 5 s; se pausa con modal abierto. |
| Acta | Acción explícita de descarga por departamento. | Recibe un `Blob` PDF y lo descarga desde el navegador. |

### Cliente HTTP y modos

- Los servicios están centralizados en `frontend/src/api/services.js`; las rutas reales son relativas a `/api/` y el cliente adjunta el Bearer automáticamente.
- `VITE_USE_MOCKS=true` (default) usa datos en memoria; no prueba el backend, Storage ni Telegram. `false` activa solicitudes HTTP reales.
- En desarrollo, Vite reenvía `/api` a `VITE_API_URL` (default `http://localhost:8000`). El despliegue productivo necesita un proxy equivalente.
- El frontend no acepta ni almacena credenciales de base de datos o claves de Supabase.
