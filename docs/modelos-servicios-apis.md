# BrickIA — Modelos, servicios y APIs

**Propósito:** guía técnica para investigar, implementar y validar los componentes del backend y sus integraciones.
**Alcance:** postventa residencial. La documentación describe el código disponible y separa explícitamente las integraciones reales de las simuladas o pendientes.

Para contratos detallados de solicitudes y respuestas, consultar [contratos de entrada y salida](./contratos-io.md). Para pautas del proyecto y colaboración, consultar [AGENTS.md](../AGENTS.md).

## 1. Modelos de datos

Los modelos ORM viven en `backend/app/models/`; el esquema PostgreSQL correspondiente está en `backend/sql/01_schema_rls.sql`. Las modificaciones de ORM deben coordinarse con el SQL y el seed.

```text
Edificio → Piso → Departamento → Recinto → Observacion → HistorialObservacion
Usuario ───────────────────────────┬──── responsable / creador
                                   └──── autor del historial
Observacion ──────────────────────────── posible duplicado de otra observación
```

| Modelo | Datos y relaciones principales | Uso |
|---|---|---|
| `Usuario` | Email único, hash de contraseña, nombre, rol, especialidad opcional, chat de Telegram opcional y estado activo. | Usuarios web (`administrador`, `inspector`, `postventa`) y subcontratistas (`subcontratista`). El acceso web no habilita login de subcontratistas. |
| `Edificio` | Nombre y dirección; contiene pisos. | Identifica el proyecto residencial. |
| `Piso` | Nombre y número; pertenece a edificio y contiene departamentos. | Parámetro de consulta del plano. |
| `Departamento` | Nombre único por piso; contiene recintos. | Unidad usada por el dashboard y el acta. |
| `Recinto` | Nombre único por departamento y coordenadas `plano_x/y/w/h`; pertenece a departamento y contiene observaciones. | Ubicación del hallazgo y posición en el plano. |
| `Observacion` | Etapa/estado, categoría, especialidad, severidad, descripción/notas, garantía, responsable/creador, plazo/fechas, rutas de evidencia, comparación IA y referencia opcional a duplicado. | Entidad central del flujo de postventa. Evidencias se guardan como rutas privadas, no como URLs permanentes. |
| `HistorialObservacion` | Observación, usuario opcional, acción, detalle JSONB y timestamp. | Auditoría de transiciones, ediciones y evidencia recibida. |
| `AuditoriaAcceso` | Usuario opcional, evento, IP, user agent, detalle JSONB y timestamp. Tabla `auditoria_accesos`. | Auditoría de login, consulta de evidencias, descarga de actas y vinculación de Telegram. Separada del historial de observaciones. |

### Esquemas de intercambio

Los Pydantic schemas son contratos de API, no tablas de base de datos. Están en `backend/app/schemas/`:

- `auth.py`: login y resumen del usuario autenticado.
- `plano.py`: respuesta del plano, departamentos, recintos y coordenadas.
- `observacion.py`: etapas, estados, severidades, filtros, página, detalle y solicitudes de confirmación/verificación.
- `ia_analysis.py`: propuesta de IA y comparación asistida de evidencias.
- `dashboard.py`: KPIs y carga de subcontratistas.

Investigar antes de cambiar campos: compatibilidad entre OpenAPI/Pydantic, columnas SQL, modelos ORM, servicios y formularios que consumen `frontend/src/api/services.js`.

## 2. Servicios y lógica de dominio

| Componente | Estado actual | Qué investigar o aplicar |
|---|---|---|
| `services/state_machine.py` | Implementado. Valida transiciones y registra historial; cerrar requiere usuario. | Añadir pruebas para cada transición permitida/prohibida y verificar que endpoints, bot y monitor llamen al mismo servicio. |
| `services/sla_rules.py` | Implementado. Define garantías, plazos, recordatorios, vencimiento y semáforo. Demo configura por defecto recordatorio a 30 s, escalamiento a 60 s y revisión periódica cada 10 s; producción contempla 24 h para instalaciones/sanitaria de severidad alta y 72 h para otros casos. | Confirmar SLAs con negocio/legal, definir severidades y zona horaria, y probar límites de vencimiento y reinicio tras rechazo. |
| `services/ia_pipeline.py` | Mock implementado. Clasifica texto con reglas, propone especialidad/responsable/plazo y marca una observación abierta del mismo recinto como posible duplicado. El audio adjunto no se transcribe. La foto no se analiza. | Evaluar por separado proveedor/API de transcripción, clasificación y visión; fijar métricas, privacidad, timeout, manejo de fallos y conjunto de pruebas. No autoasignar ni cerrar. Con `USE_MOCK_AI=false`, devuelve servicio no disponible hasta integrar proveedor. |
| `services/acta_generator.py` | Implementado localmente con ReportLab. Genera PDF con observaciones, evidencias, resumen de garantías y mantención. | Probar datos extensos, caracteres especiales, varias páginas y enlaces firmados; conservar mensaje de documento sujeto a revisión humana. |
| `db/storage.py` | Adaptador backend para subir evidencia y crear URLs firmadas de Supabase Storage. | Verificar bucket privado, permisos, límites de carga, expiración y tratamiento de errores con credenciales reales. Nunca exponer la service-role key al frontend. |
| `bot/runner.py` y `bot/notifier.py` | Telegram Long Polling y notificaciones están implementados; requieren token y `telegram_chat_id` reales para entrega. | Probar autorización del chat, fotos, reintentos, límites/rate limits de Telegram y apagado limpio del polling. |
| `scheduler/monitor_sla.py` | Monitor periódico integrado al `lifespan`; usa advisory lock para ejecutar workers en una sola réplica. | Probar reinicios, errores de red y despliegue multi-réplica. Usar conexión PostgreSQL compatible con advisory locks; no usar pooler en modo transacción para el lock. |
| `services/assignment_edit.py` | Reedición de asignaciones: estados editables (`asignada`, `escalada`), detección de cambios reales y reinicio de recordatorio/escalamiento al cambiar responsable. | Probar la matriz de estados y el reinicio de flags en la base de datos real. |
| `services/telegram_linking.py` | Códigos de vinculación de un solo uso: generación, HMAC con `JWT_SECRET_KEY` como pepper y vigencia de 24 h. | Rotar `JWT_SECRET_KEY` invalida códigos pendientes. Revisar límites de intentos del comando `/vincular` antes de producción. |
| `services/audit.py` | Registro de eventos de acceso sin secretos ni datos personales en el detalle. | Revisar con legal la retención de IP y user agent. |

### Reglas que deben preservarse

- Estados: `borrador_ia`, `asignada`, `pendiente_verificacion`, `rechazada`, `cerrada` y `escalada`.
- La confirmación de asignación y el cierre requieren una acción humana autorizada.
- Rechazo requiere comentario; nueva evidencia vuelve a revisión y reinicia el plazo conforme a reglas.
- Toda transición o edición manual relevante debe conservar trazabilidad en `historial_observaciones`.
- La comparación de imágenes actual no determina si una observación está resuelta; el inspector decide.
- Los códigos de vinculación de Telegram se guardan solo como HMAC, vencen a las 24 h y son de un solo uso.
- Los eventos de `auditoria_accesos` no guardan contraseñas, emails ni códigos en su detalle.

## 3. APIs internas de BrickIA

Prefijo `/api`; JWT Bearer en todas excepto login. Los roles especificados son los guards del backend.

| Método y ruta | Roles | Función |
|---|---|---|
| `POST /api/auth/login` | Público | Valida credenciales web y emite JWT. |
| `GET /api/plano/{piso_id}` | Usuario autenticado | Devuelve departamentos, recintos, coordenadas y semáforos. |
| `POST /api/observaciones/analizar` | Administrador, inspector | Recibe foto/nota, genera propuesta y guarda borrador. |
| `PATCH /api/observaciones/{id}/confirmar-asignacion` | Inspector | Confirma cambios, asigna responsable, registra auditoría e intenta notificar. |
| `PATCH /api/observaciones/{id}/editar-asignacion` | Inspector | Reedita categoría, severidad, responsable, descripción y plazo en estado `asignada` o `escalada`; avisa al responsable anterior si cambia. |
| `POST /api/usuarios/{usuario_id}/codigo-telegram` | Administrador | Genera un código de vinculación de Telegram de un solo uso para un subcontratista. |
| `POST /api/usuarios/{usuario_id}/desvincular-telegram` | Administrador | Quita la vinculación de Telegram de un subcontratista. |
| `GET /api/observaciones` | Usuario autenticado | Lista con filtros y paginación. |
| `GET /api/observaciones/{id}` | Usuario autenticado | Entrega detalle, evidencia firmada e historial. |
| `PATCH /api/observaciones/{id}/verificar` | Inspector | Aprueba o rechaza evidencia. |
| `POST /api/observaciones/{id}/evidencia-despues` | Administrador, inspector, postventa | Recibe evidencia y solicita verificación humana. |
| `GET /api/dashboard/kpis` | Administrador, inspector, postventa | Devuelve KPI y departamentos en riesgo. |
| `GET /api/actas/{departamento_id}` | Usuario autenticado | Genera y descarga el acta PDF. |
| `GET /health` | Público | Comprueba disponibilidad HTTP; no verifica por sí solo PostgreSQL. |

La lista completa de campos, tipos, formatos multipart y respuestas está en [contratos-io.md](./contratos-io.md). Las rutas se registran en `backend/app/api/router.py`; conservar esa fuente como referencia al agregar endpoints.

## 4. APIs y servicios externos a evaluar

| Integración | Estado y límites | Investigación / validación antes de producción |
|---|---|---|
| PostgreSQL / Supabase Database | Acceso del backend por SQLAlchemy Async y `asyncpg`; frontend no conecta directamente. | Probar `DATABASE_URL`, TLS/conexión, pool, índices, backup/migraciones y RLS con credenciales de staging. |
| Supabase Storage | Usado desde backend con `SUPABASE_SERVICE_ROLE_KEY`; evidencias privadas y URLs firmadas temporales. | Crear bucket privado, probar carga/descarga/expiración, límites y políticas. Nunca devolver claves privilegiadas. |
| Telegram Bot API | `python-telegram-bot` Long Polling implementado; sin webhook. | Crear bot de prueba, configurar token/chat, probar envío y recepción de evidencia, errores/rate limit y operación con una réplica worker. |
| Proveedor de IA | No integrado. La implementación actual es mock y falla explícitamente con 503 si se desactiva el mock sin configurar proveedor. | Comparar capacidades de transcripción, clasificación en español chileno y visión; evaluar costo, privacidad/retención, latencia, límites, disponibilidad, controles de salida y opción de reemplazo. |
| PDF | ReportLab se ejecuta en backend; no depende de API externa. | Validar visualmente el PDF y enlaces firmados en entorno de integración. |
| JWT | Emisión y validación propias en FastAPI; no hay proveedor externo de identidad. | Revisar secreto, expiración, rotación, algoritmos permitidos y revocación según despliegue. |

No añadir proveedor o SDK hasta seleccionar responsablemente la integración, actualizar `.env.example`/dependencias y definir pruebas sin credenciales reales. Los secretos se mantienen en el backend.

## 5. Orden sugerido de aplicación

1. Acordar contrato de campos y roles; revisar los documentos de requerimientos y entrada/salida.
2. Aplicar cambios de datos coordinando ORM, SQL/RLS y seed ficticio; validar migración en base de prueba.
3. Implementar o ajustar servicio de dominio con pruebas de transición, auditoría y SLA.
4. Conectar endpoint y frontend usando únicamente contratos acordados; mantener mocks disponibles.
5. Integrar Supabase Storage, Telegram y el proveedor IA en staging; cubrir errores y límites antes de activar producción.
6. Ejecutar backend tests y build frontend; documentar variables, comportamiento real probado y dependencias externas pendientes.

### Criterios mínimos de aceptación

- Ninguna asignación o cierre ocurre sin acción humana autorizada.
- Las transiciones y ediciones quedan auditadas; los estados inválidos responden con error explícito.
- El frontend no recibe secretos de base de datos, Storage ni IA.
- El modo mock no se confunde con integración real; respuestas simuladas se identifican como tales.
- Las llamadas externas fallidas se muestran/registran como fallidas y nunca se convierten en éxito silencioso.
