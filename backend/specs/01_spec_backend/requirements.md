# Especificación 01 · Requisitos del backend

**Fuente:** `docs/requerimientos.md` (versión 1.0).
**Rama:** `feature/backend-specs`, creada desde `origin/develop` (commit `64bcce6`).
**Alcance:** solo requisitos que el backend (FastAPI, PostgreSQL, Storage, workers) cumple o debe cumplir. Los puntos de frontend se marcan como fuera de alcance.

## Cómo leer las tablas

Cada requisito tiene un cuadro. Marca con `[x]` el estado que corresponde:

- **Implementado:** el código cumple el criterio del requisito.
- **No implementado:** el criterio no está en el código.
- **Parcial:** una parte está implementada y otra falta. La parte pendiente se describe en *Pendiente*.

## Resumen

| ID | Requisito | Estado |
|---|---|---|
| RF-01 | Autenticar usuarios y aplicar roles | Implementado |
| RF-02 | Mantener el producto en la etapa postventa | Implementado |
| RF-03 | Consultar plano, departamentos, recintos y semáforos | Implementado |
| RF-04 | Crear una observación desde una foto y nota opcional | Implementado |
| RF-05 | Proponer clasificación, severidad, garantía, responsable y plazo | Implementado (modo mock) |
| RF-06 | Permitir que el inspector edite y confirme la asignación | Implementado |
| RF-07 | Recibir foto de corrección y solicitar revisión | Implementado |
| RF-08 | Aprobar o rechazar evidencia con intervención humana | Implementado |
| RF-09 | Recordar y escalar vencimientos | Implementado |
| RF-10 | Consultar y filtrar observaciones | Implementado |
| RF-11 | Mostrar KPI ejecutivos y departamentos en riesgo | Implementado |
| RF-12 | Descargar acta PDF bajo acción humana | Implementado |
| RF-13 | Mantener datos ficticios para demo | Implementado |
| RNF-01 | Seguridad de acceso a PostgreSQL y Storage | Implementado |
| RNF-02 | Autorización con JWT, guards por rol y RLS | Implementado |
| RNF-03 | Human-in-the-loop | Implementado |
| RNF-04 | Modularidad | Implementado |
| RNF-05 | Rendimiento (backend) | Implementado |
| RNF-06 | Workers con lifespan y advisory lock | Implementado |
| RNF-07 | Configuración mediante `.env` | Implementado |
| RNF-08 | Privacidad y auditoría | Implementado |
| RNF-09 | Compatibilidad | Implementado |

RNF-10 (usabilidad) es de interfaz y queda fuera de este documento.

---

## Requisitos funcionales

### RF-01 · Autenticar usuarios y aplicar roles

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `POST /api/auth/login` emite JWT con rol (`app/api/endpoints/auth.py`). `get_current_user` y `require_roles` validan el Bearer (`app/core/dependencies.py`). `UserRole` solo contiene `administrador`, `inspector` y `postventa` (`app/core/security.py`), así que un subcontratista no puede obtener ni usar un token.

**Vinculación:** `POST /api/usuarios/{id}/codigo-telegram` genera un código de un solo uso, válido 24 h. El subcontratista lo envía con `/vincular CODIGO` en chat privado del bot (`app/bot/runner.py`). Solo se guarda el HMAC del código (`app/services/telegram_linking.py`). `POST /api/usuarios/{id}/desvincular-telegram` revierte la vinculación.

**Pendiente:** prueba en vivo con un bot real y un chat de subcontratista. Requiere `TELEGRAM_BOT_TOKEN`.

### RF-02 · Mantener el producto en la etapa postventa

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `POST /api/observaciones/analizar` rechaza cualquier etapa distinta de `postventa` con 422 (`app/api/endpoints/observaciones.py`). El esquema `EtapaObservacion` restringe los valores.

**Nota:** que el frontend fije la etapa es parte de la interfaz y no se evalúa aquí.

### RF-03 · Consultar plano, departamentos, recintos y semáforos

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `GET /api/plano/{piso_id}` devuelve departamentos y recintos con conteos de abiertas y vencidas (`app/api/endpoints/plano.py`). El semáforo sigue la regla del requisito: rojo con escalamiento o severidad alta vencida, amarillo con abiertas y verde sin abiertas.

### RF-04 · Crear una observación desde una foto y nota opcional

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `POST /api/observaciones/analizar` exige `foto_antes`. El texto y el audio son opcionales. La observación se guarda como `borrador_ia` con historial `propuesta_ia_creada` y no envía notificación.

### RF-05 · Proponer clasificación, severidad, garantía, responsable y plazo; advertir duplicados

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `app/services/ia_pipeline.py` clasifica por palabras clave cuando `USE_MOCK_AI=true`. Propone un responsable activo con la especialidad detectada y marca `duplicado_de_id` si existe una observación abierta en el mismo recinto. El plazo y la garantía salen de `app/services/sla_rules.py`.

**Nota:** es una implementación en modo mock. No hay análisis visual de la foto ni proveedor de IA real. Si `USE_MOCK_AI=false`, responde 503.

### RF-06 · Permitir que el inspector edite y confirme la asignación

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `PATCH /api/observaciones/{id}/confirmar-asignacion` es exclusivo del inspector. Valida que el responsable sea un subcontratista activo (422), cambia a `asignada`, registra el historial, guarda las ediciones manuales (`clasificacion_o_plazo_editado`) e intenta notificar por Telegram.

**Reedición:** `PATCH /api/observaciones/{id}/editar-asignacion` permite cambiar categoría, severidad, responsable, descripción y plazo en estado `asignada` o `escalada` (`app/services/assignment_edit.py`). Cada cambio queda en el historial. Si cambia el responsable, el anterior recibe aviso de cancelación y el nuevo recibe la asignación. Fuera de esos estados responde 409.

**Pendiente:** prueba en vivo de las notificaciones de Telegram.

### RF-07 · Recibir foto de corrección y solicitar revisión

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `POST /api/observaciones/{id}/evidencia-despues` (web) y el comando `/evidencia` del bot de Telegram (`app/bot/runner.py`) aceptan foto en estados `asignada`, `rechazada` o `escalada`. La observación pasa a `pendiente_verificacion`. La comparación es el mensaje conservador de `compare_evidence`, como indica el requisito.

### RF-08 · Aprobar o rechazar evidencia con intervención humana

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `PATCH /api/observaciones/{id}/verificar` es exclusivo del inspector. Aprobar pasa a `cerrada` y registra `fecha_cierre`. Rechazar exige comentario no vacío (validador en `app/schemas/observacion.py`), vuelve a `rechazada` y reinicia el plazo. La máquina de estados impide el cierre sin usuario (`app/services/state_machine.py`). Pruebas: `test_only_human_approval_closes_observation` y `test_rejected_evidence_can_be_resubmitted_but_not_closed_automatically`.

### RF-09 · Recordar y escalar vencimientos

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `app/scheduler/monitor_sla.py` se ejecuta en `lifespan` cada `SLA_POLL_INTERVAL_SECONDS`. En demo, el recordatorio sale a los 30 s y el escalamiento a los 60 s tras la asignación. En producción, el escalamiento ocurre al llegar a `plazo_limite`. Escalar pasa la observación a `escalada` y notifica a postventa y administración. Ninguna transición de escalamiento cierra la observación.

### RF-10 · Consultar y filtrar observaciones

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `GET /api/observaciones` filtra por `estado`, `departamento`, `especialidad` y `etapa`. Pagina con `limit` (1 a 500, por defecto 100) y `offset`, y ordena por creación descendente (`app/api/endpoints/observaciones.py`).

### RF-11 · Mostrar KPI ejecutivos y departamentos en riesgo

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `GET /api/dashboard/kpis` devuelve cumplimiento SLA, tiempo promedio de cierre, departamentos en riesgo, conteos por etapa y carga por subcontratista (`app/api/endpoints/dashboard.py`).

### RF-12 · Descargar acta PDF bajo acción humana

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `GET /api/actas/{departamento_id}` genera un PDF con las observaciones, las referencias de evidencia con enlaces firmados, el resumen de garantías LGUC y las recomendaciones de mantención (`app/services/acta_generator.py`). El documento indica que no representa una firma ni una aprobación. Prueba: `test_acta_is_pdf_and_evidence_links_are_clickable`.

**Nota:** los enlaces firmados dentro del PDF vencen a la hora.

### RF-13 · Mantener datos ficticios para demo

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `backend/sql/02_seed_demo.sql` carga un edificio, el piso 4, dos departamentos, nueve recintos y siete usuarios ficticios. Las contraseñas demo son de prueba y el README pide cambiarlas antes de usar un entorno no desechable.

---

## Requisitos no funcionales

### RNF-01 · Seguridad de acceso a PostgreSQL y Storage

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** solo el backend usa la conexión a PostgreSQL (`app/db/session.py`) y el SDK de Storage (`app/db/storage.py`). El bucket `brickia-evidencias` se crea como privado en `sql/01_schema_rls.sql` y las fotos se entregan con URLs firmadas de una hora.

### RNF-02 · Autorización con JWT, guards por rol y RLS

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** JWT Bearer, `require_roles` en cada endpoint protegido y RLS habilitado en las siete tablas de `sql/01_schema_rls.sql` sin políticas públicas. Esta última parte está verificada en el proyecto `zafiro-postgres-brickia`.

**Nota:** no hay pruebas de los guards por endpoint. Solo `test_domain.py` cubre el dominio.

### RNF-03 · Human-in-the-loop

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** la IA solo propone. Asignar y verificar requieren al inspector. El texto de comparación indica que el análisis no determina el cierre.

### RNF-04 · Modularidad

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** el backend separa `api/endpoints`, `schemas`, `models`, `services`, `bot`, `scheduler` y `db`. Los cambios de modelos ORM se reflejan en `sql/01_schema_rls.sql`.

### RNF-05 · Rendimiento (backend)

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** el listado está paginado (RF-10). El plano y el dashboard calculan semáforos y KPI con agregaciones SQL (`plano.py`, `dashboard.py`).

**Nota:** el polling de 5 s con pausa en modal es de frontend y no se evalúa aquí.

### RNF-06 · Workers con lifespan y advisory lock

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `app/main.py` inicia el bot de Telegram y el monitor SLA en `lifespan`, detrás de `pg_try_advisory_lock`. Al cerrar, libera el lock y detiene los workers.

**Nota:** el código no verifica que la conexión sea directa o de sesión. Ese requisito es operativo y está documentado en el README.

### RNF-07 · Configuración mediante `.env`

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `app/core/config.py` lee URLs, secretos, CORS, límites de carga, parámetros SLA y modo mock desde `.env`. `backend/.gitignore` excluye `.env`.

### RNF-08 · Privacidad y auditoría

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** cada transición y edición relevante queda en `historial_observaciones` con usuario y marca de tiempo. Las fechas son timezone-aware (UTC). Los datos demo son ficticios.

**Evidencia nueva:** la tabla `auditoria_accesos` registra `login_ok`, `login_fallido`, `evidencia_consultada`, `acta_descargada` y los eventos de vinculación de Telegram (`app/services/audit.py`). El email intentado y los códigos no se guardan. Pruebas: `test_audit.py`.

**Pendiente:** definir la retención de IP y user agent con legal.

### RNF-09 · Compatibilidad

| Estado | Marca |
|---|---|
| Implementado | [x] |
| No implementado | [ ] |
| Parcial | [ ] |

**Evidencia:** `backend/requirements.txt` declara FastAPI, Pydantic v2 (`>=2.8`), SQLAlchemy 2.0 asíncrono con asyncpg y PostgreSQL.

**Nota:** la versión de Python (3.12 o superior) está documentada en el README, pero no hay `pyproject.toml` ni `.python-version` que la fijen.

---

## Limitaciones conocidas

Estas limitaciones vienen de `docs/requerimientos.md` y afectan los cuadros anteriores:

- No hay proveedor real de IA, transcripción de audio ni análisis visual. Con `USE_MOCK_AI=false` el análisis responde 503.
- Supabase y Telegram necesitan credenciales reales y una prueba de integración. Las pruebas locales no aplican el SQL a una base real.
- `GET /health` solo comprueba disponibilidad HTTP. No verifica la base de datos.
