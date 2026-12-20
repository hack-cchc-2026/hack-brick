# Plan técnico de la demo

Implementa las specs [001](specs/001-panel-administrador/spec.md), [002](specs/002-vista-propietario/spec.md) y [003](specs/003-correo-subcontratista/spec.md).

## Flujo de estados

| Estado | Entra cuando | Sale cuando |
|---|---|---|
| Detectado | Llega la foto del problema | El administrador la aprueba o rechaza |
| Requiere más evidencia | Se rechaza la foto del problema | El propietario envía otra |
| En diagnóstico | Se aprueba la foto, o se rechaza la foto "después" | El administrador aprueba un subcontratista |
| En reparación | Se aprueba un subcontratista | Se aprueba la foto "después" |
| Cerrado conforme | Se aprueba la foto "después" | Final. Habilita la ficha |

Rechazar la foto "después" suma un rechazo de servicio y reabre el diagnóstico: el administrador vuelve a llamar al mismo subcontratista o pide el siguiente.

## Qué hace la IA y qué no

- **Gemini** clasifica la foto con el catálogo, describe la señal y sugiere causa y reparación. Compara las fotos de antes y después. Nunca cambia el estado de un caso.
- **Dos modelos a la vez:** cada foto se consulta con `gemini-3.8-flash` y con `gemini-3.1-flash-lite`. Se usa el primero si responde en 5 segundos; si está saturado, el segundo. Cuesta una consulta más por foto, pero la solicitud llega a tiempo.
- **El subcontratista se elige con reglas**, no con un modelo: 50 % cumplimiento de plazos, 30 % servicios sin rechazo, 20 % capacidad libre. Solo compiten los de la especialidad de la falla. Así la propuesta es explicable y tiene pruebas.
- Mediciones, cruce con planos y especificaciones técnicas aparecen como "Pendiente" en la ficha.
- Sin clave o sin respuesta del modelo, el caso llega sin análisis y se clasifica a mano. No se inventan resultados.

## Datos

Esquema `brickia` en PostgreSQL de Supabase, definido en `backend/sql/001_esquema.sql`. No usa las tablas de `public`. Las fotos y fichas van a un bucket privado y el backend las entrega.

## Contrato de la API

Prefijo `/api`. Los errores responden `{"detail": "mensaje"}`: 404 no existe, 409 el estado no lo permite, 422 dato inválido.

| Método y ruta | Uso |
|---|---|
| `GET /salud` | Estado del servicio y si la IA tiene clave |
| `GET /catalogo` | Fallas del catálogo y severidades |
| `GET /propietarios` | Unidades para la sesión simulada |
| `POST /propietarios/{id}/fallas` | Foto del problema (`foto`, `recinto`, `descripcion`) |
| `GET /fallas?permiso=&propietario=&orden=fecha\|rechazos` | Lista de casos |
| `GET /fallas/{id}` | Detalle, fotos, propuesta, afectados e historial |
| `POST /fallas/{id}/fotos` | Nueva foto del problema o foto "después", según el estado |
| `POST /fallas/{id}/decision-foto` | `{aprobada, motivo, codigo, severidad}` |
| `POST /fallas/{id}/propuesta/aprobar` | `{plazo}` (fecha). Asigna y envía la orden por correo |
| `POST /fallas/{id}/propuesta/rechazar` | `{motivo}` opcional |
| `POST /fallas/{id}/propuesta/siguiente` | Pide el siguiente mejor |
| `PUT /fallas/{id}/afectados` | `{propietarios: [id]}` |
| `POST /fallas/{id}/ficha` | Genera la ficha de un caso cerrado |
| `GET /fotos/{id}` y `GET /fichas/{id}` | Archivos |
| `GET /permisos` | Contadores por permiso de edificación |
| `GET /alertas?limite=` | Alertas por riesgo, y total |
| `GET /notificaciones?propietario=` | Bandeja; sin propietario, la del administrador |
| `POST /notificaciones/{id}/leer` | Marca como leída |

## Dependencias y por qué están

| Dependencia | Motivo |
|---|---|
| fastapi, uvicorn, python-multipart | API y carga de archivos |
| psycopg | PostgreSQL de Supabase |
| httpx | Supabase Storage y Resend por HTTP, sin SDK adicional |
| google-genai | Gemini, aprobado por el equipo |
| pillow, pillow-heif | Validar fotos y convertir HEIC de iPhone, que el navegador no muestra |
| reportlab | Ficha en PDF |
| python-dotenv, tzdata | Configuración y hora de Chile en Windows |
| react, react-dom, vite, @vitejs/plugin-react | Interfaz |
| @fontsource-variable/archivo | Tipografía incluida en la app, sin depender de internet |

## Servicio de correo

Resend envía la orden de reparación. Se usa su API por HTTPS porque Render gratis bloquea los puertos de SMTP, lo que descarta Gmail directo. Sin dominio propio, solo entrega al correo dueño de la cuenta de Resend. Recibe la foto, la dirección y el contacto del propietario; no recibe su RUT.

## Seguridad de la demo

No hay usuarios ni roles autenticados. Para abrirla en una red compartida se define `CLAVE_ACCESO`: una clave única que protege toda la API con una cookie. `POST /api/acceso` la recibe. Quien la tenga puede actuar con cualquiera de los dos roles. En Render la conexión es HTTPS y la clave es obligatoria; en una WiFi local es HTTP, sin cifrar.

## Publicación

Un solo servicio en Render entrega la API y la web compilada, así no hace falta CORS ni una segunda dirección. Debe correr una sola instancia: al iniciar, la API cierra los análisis que quedaron a medias. El celular achica la foto antes de enviarla.
