# BrickIA — Requerimientos

**Versión:** 1.0 · **Estado:** línea base del código actual · **Alcance:** postventa residencial.

Esta especificación describe lo que existe hoy. Los puntos marcados como simulados o pendientes no deben presentarse como capacidades reales ya integradas.

## Requerimientos funcionales

| ID | Requerimiento | Criterio / estado |
|---|---|---|
| RF-01 | Autenticar usuarios y aplicar roles `administrador`, `inspector` y `postventa`. | Login entrega JWT; endpoints protegidos usan `Authorization: Bearer`. Los subcontratistas no inician sesión web: se vinculan por Telegram. |
| RF-02 | Mantener el producto en la etapa `postventa`. | La captura solo acepta `etapa=postventa`; el frontend la fija y los datos mock también la usan. |
| RF-03 | Consultar plano de piso, departamentos, recintos y semáforos. | Muestra conteos abiertos/vencidos; rojo por escalamiento o severidad alta vencida, amarillo por abiertas y verde sin abiertas. |
| RF-04 | Crear una observación desde una foto y nota opcional. | Foto obligatoria; texto y audio opcionales. Se guarda como `borrador_ia`, sin notificar todavía. |
| RF-05 | Proponer clasificación, severidad, garantía, responsable y plazo; advertir posibles duplicados. | `USE_MOCK_AI=true` usa clasificación heurística de texto y considera posible duplicado si ya existe una observación abierta en el mismo recinto. No analiza visualmente la foto. |
| RF-06 | Permitir que el inspector edite y confirme la asignación. | La confirmación cambia a `asignada`, registra el historial e intenta notificar por Telegram. |
| RF-07 | Recibir foto de corrección y solicitar revisión. | Disponible por endpoint autenticado y por Telegram Long Polling. Cambia a `pendiente_verificacion`; la comparación visual es actualmente un mensaje conservador, no análisis de imagen real. |
| RF-08 | Aprobar o rechazar evidencia con intervención humana. | Solo el inspector verifica. Rechazar exige comentario, reabre el trabajo y reinicia el plazo; aprobar explícitamente cambia a `cerrada`. No existe cierre automático. |
| RF-09 | Recordar y escalar vencimientos. | Monitor en `lifespan`; demo usa intervalos configurables (30/60 s por defecto), producción propone SLA de 24/72 h. El escalamiento nunca cierra observaciones. |
| RF-10 | Consultar y filtrar observaciones. | Filtros por estado, departamento, especialidad y etapa; paginación con límite por defecto 100 y máximo 500. |
| RF-11 | Mostrar KPI ejecutivos y departamentos en riesgo. | Incluye cumplimiento SLA, tiempo promedio de cierre, carga por subcontratista y conteos por etapa. |
| RF-12 | Descargar acta PDF bajo acción humana. | Incluye observaciones, referencias de evidencia con enlaces firmados, resumen de garantías LGUC y recomendaciones de mantención. No firma ni aprueba el documento. |
| RF-13 | Mantener datos ficticios para demo. | Seed acotado: edificio, piso 4, dos departamentos, nueve recintos y usuarios ficticios; no usar datos personales reales. |

### Estados de observación

`borrador_ia` → `asignada` → `pendiente_verificacion` → `cerrada` o `rechazada`.
Una observación rechazada puede volver a verificación tras una nueva evidencia. Las asignadas o rechazadas pueden pasar a `escalada` al vencer el plazo. Cada transición y edición relevante debe quedar en `historial_observaciones`.

## Requerimientos no funcionales

| ID | Requerimiento |
|---|---|
| RNF-01 Seguridad | PostgreSQL y Storage se acceden exclusivamente desde FastAPI. El frontend nunca usa SDK ni claves de Supabase. Storage es privado y las fotos se entregan con URLs firmadas temporales. |
| RNF-02 Autorización | JWT Bearer y guards por rol; RLS habilitado en las tablas sin políticas de acceso público. |
| RNF-03 Human-in-the-loop | La IA propone; el inspector confirma asignaciones y cierres. Las comparaciones no se representan como aprobación. |
| RNF-04 Modularidad | Separar interfaz, cliente HTTP, endpoints, esquemas, modelos y servicios de dominio. Coordinar cambios ORM con el SQL correspondiente. |
| RNF-05 Rendimiento | Listado paginado; KPI y semáforos calculados mediante agregaciones SQL; frontend actualiza datos cada 5 s y pausa polling con modal abierto. |
| RNF-06 Workers | Telegram Long Polling y monitor SLA inician/detienen con `lifespan`. Advisory lock evita workers duplicados; para Supabase se requiere conexión directa o pooler de sesión, no pooler de transacciones. |
| RNF-07 Configuración | URLs, secretos, CORS, límites de carga, SLA y modo mock se configuran mediante `.env`; nunca versionar valores secretos. |
| RNF-08 Privacidad y auditoría | La información demo es ficticia. Fechas se manejan con zona horaria y acciones relevantes quedan auditadas. |
| RNF-09 Compatibilidad | Backend Python 3.12+, FastAPI, Pydantic v2, SQLAlchemy Async y PostgreSQL; frontend React/Vite. |
| RNF-10 Usabilidad | Interfaz adaptable a móvil y escritorio; estados, propuestas de BrickIA y acciones humanas se distinguen visualmente. |

## Limitaciones conocidas

- No hay proveedor real de IA, transcripción de audio ni análisis visual conectado. Si `USE_MOCK_AI=false`, el análisis devuelve 503 hasta integrar uno.
- Supabase y Telegram requieren credenciales reales y una prueba de integración; las pruebas locales no aplican el SQL a una base real.
- `GET /health` es una comprobación de disponibilidad HTTP; no sustituye una comprobación de base de datos.
