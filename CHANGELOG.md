# Historial de versiones

## 0.2.0 (2026-12-20)

- **Orden por correo:** al asignar un subcontratista, sus datos de trabajo llegan al correo configurado, con la foto de la falla.

## 0.1.0 (2026-12-19)

Primera versión: la demo de BrickIA para el Hack 2026 CChC.

### Funciones

- **Propietario:** guía por recinto, envío de fotos, seguimiento de sus casos y foto "después".
- **Administrador:** solicitudes, casos con filtro por permiso, alertas y bandeja de mensajes.
- **Agente:** clasifica la foto con Gemini según un catálogo de 16 fallas de cerámicas y puertas. Usa un segundo modelo si el principal está saturado.
- **Subcontratistas:** propuesta con reglas explicables y opción de pedir el siguiente mejor.
- **Alertas:** al llegar a 4 y a 6 propietarios afectados en un mismo permiso de edificación.
- **Ficha técnica:** PDF por cada fallo cerrado.
- **Despliegue:** un solo servicio en Render, con clave de acceso y uso desde celular y computador a la vez.

### Límites conocidos

- No hay usuarios ni roles autenticados.
- Las medidas y el cruce con planos aparecen como "Pendiente" en la ficha.
- Los subcontratistas no reciben avisos.
