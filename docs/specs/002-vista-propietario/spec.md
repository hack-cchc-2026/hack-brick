# Especificación 002: Vista del propietario

**Estado:** aprobada para la demo.

## 1. Contexto y objetivo

El propietario recibe su vivienda y no sabe qué revisar ni cómo dejar constancia. Esta vista lo guía por recinto, le permite enviar una foto de cada falla y seguir su reparación hasta el cierre.

## 2. Usuarios

- **Propietario:** revisa su unidad, envía fotos y sigue sus casos.

## 3. Historias de usuario

- **HU-1:** Como propietario, quiero saber qué revisar en cada recinto, para no pasar por alto una falla.
- **HU-2:** Como propietario, quiero enviar una foto de la falla, para que quede registrada con fecha.
- **HU-3:** Como propietario, quiero ver el estado de mis casos, para saber qué falta.
- **HU-4:** Como propietario, quiero enviar la foto "después", para que el administrador valide el cierre.

## 4. Requisitos funcionales

- **RF-1: Guía.** El sistema debe mostrar, por recinto, qué revisar en cerámicas y puertas.
- **RF-2: Unidad de la demo.** Mientras no exista inicio de sesión, el sistema debe permitir elegir la unidad desde la que se actúa.
- **RF-3: Enviar falla.** Cuando el propietario envía una foto con su recinto, el sistema debe registrar la falla con fecha de reporte. La descripción es opcional.
- **RF-4: Formatos.** El sistema debe aceptar JPEG, PNG, WebP, HEIC y HEIF de hasta 10 MB. Si el archivo no es una imagen válida, entonces el sistema debe rechazarlo con un mensaje claro.
- **RF-5: Solicitud al administrador.** Cuando la foto se recibe, el sistema debe presentar la solicitud con sus detalles en el panel en unos 5 segundos, con un máximo de 10.
- **RF-6: Solo su unidad.** El sistema debe mostrar al propietario solo las fallas de su unidad, con estado, plazo e historial.
- **RF-7: Rechazo.** Cuando el administrador rechaza una foto, el sistema debe mostrar el motivo al propietario en su bandeja.
- **RF-8: Nueva foto.** Mientras el caso requiera más evidencia, el sistema debe permitir enviar una nueva foto del problema.
- **RF-9: Foto "después".** Mientras el caso esté en reparación, el sistema debe permitir enviar la foto "después" con un comentario opcional.

## 5. Casos límite

- **Agente no disponible o lento:** la solicitud llega igual al administrador, marcada sin análisis, y él la clasifica a mano.
- **Foto que no muestra una falla del catálogo:** el agente lo indica y el administrador decide.

## 6. Fuera de alcance

- Firma en pantalla. La ficha deja los espacios de firma.
- Avisos externos al propietario.
