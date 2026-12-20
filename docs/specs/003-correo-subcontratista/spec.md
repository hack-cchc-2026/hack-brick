# Especificación 003: Orden de reparación por correo

**Estado:** pedida por el equipo, implementada para la demo.

## 1. Contexto y objetivo

Al asignar un caso, el subcontratista necesita saber qué falló, dónde y para cuándo. Como los subcontratistas de la demo son ficticios, la orden llega a un único correo del equipo, con el mismo contenido que recibiría la empresa.

## 2. Requisitos funcionales

- **RF-1: Envío.** Cuando el administrador aprueba un subcontratista, o vuelve a llamar al mismo, el sistema debe enviar la orden de reparación.
- **RF-2: Contenido.** La orden debe incluir empresa, folio, tipo de falla, severidad, plazo, proyecto, dirección, unidad, recinto, contacto del propietario, comentario, foto aprobada y, si existe, la propuesta del agente. Si es un nuevo llamado, incluye el motivo del último rechazo.
- **RF-3: Datos que no se envían.** La orden no debe incluir el RUT del propietario ni el puntaje de la empresa.
- **RF-4: Propuesta del agente.** Se presenta como propuesta por confirmar en terreno. Si el administrador corrigió el tipo de falla, se omite, porque describe otra falla.
- **RF-5: Sin bloqueo.** Si el correo falla, entonces la asignación se mantiene.
- **RF-6: Historial.** El resultado del envío, aceptado o fallido, queda en el historial del caso.
- **RF-7: Destino fijo.** El destino se configura en el servidor. La interfaz no lo muestra ni permite cambiarlo.

## 3. Contrato

No cambia la API: se dispara con `POST /api/fallas/{id}/propuesta/aprobar`. El resultado se lee en `historial` de `GET /api/fallas/{id}`.

Variables del backend: `RESEND_API_KEY`, `CORREO_DESTINO` y, opcional, `CORREO_REMITENTE`.

## 4. Fuera de alcance

- Enviar a cada subcontratista. Requiere un dominio propio verificado y sus correos reales.
- Reintentos automáticos, WhatsApp, Telegram y respuestas del subcontratista.
