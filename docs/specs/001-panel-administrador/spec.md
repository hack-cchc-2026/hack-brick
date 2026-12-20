# Especificación 001: Panel del administrador

**Estado:** borrador para revisión.
**Proyecto:** BrickIA, gestión de postventa residencial en Chile.

## 1. Contexto y objetivo

Los propietarios reportan fallas de construcción en sus viviendas recién entregadas, una por una. Nadie las cruza entre viviendas del mismo proyecto, así que un defecto repetido se detecta tarde, cuando ya hay reclamos formales o una demanda colectiva.

El panel del administrador permite revisar las fotos de cada falla, aprobar la propuesta de subcontratista que hace el agente, generar el acta de las fallas resueltas y ver, por proyecto, cuándo las fallas acumuladas exigen actuar antes de que se conviertan en un reclamo colectivo.

**Objetivo:** que el administrador valide cada falla, asigne su reparación con aprobación humana y reciba una alerta temprana por proyecto, antes de llegar al umbral de la Ley 20.443.

**Por qué:** la Ley 20.443 permite la demanda colectiva cuando hay 6 propietarios afectados por defectos de construcción en un mismo permiso de edificación. La alerta se dispara antes, cuando 4 o más propietarios afectados están bajo el mismo permiso, para dar tiempo a corregir las fallas.

## 2. Usuarios

- **Administrador:** persona de la empresa que revisa fotos, aprueba asignaciones, genera actas y ve las alertas. Es el único usuario de este panel.
- **Propietario:** origen de las fallas y de las fotos que el administrador revisa. No usa este panel.
- **Subcontratista:** ejecuta la reparación. No tiene acceso a la aplicación. Fuera de esta especificación.
- **Agente de IA:** identifica la falla y propone un subcontratista. No asigna ni cierra; solo propone.

## 3. Historias de usuario

- **HU-1:** Como administrador, quiero recibir un aviso cada vez que llega una foto, para revisarla sin buscarla.
- **HU-2:** Como administrador, quiero una bandeja con todos los avisos, para no perder ninguno.
- **HU-3:** Como administrador, quiero aprobar o rechazar cada foto, para validar la falla antes de asignarla.
- **HU-4:** Como administrador, quiero aprobar la propuesta del agente o pedir otra alternativa, para asignar al subcontratista adecuado.
- **HU-5:** Como administrador, quiero generar el acta de una falla resuelta y verificada, para tener respaldo documental.
- **HU-6:** Como administrador, quiero ver las alertas ordenadas por riesgo de escalamiento, para atender primero lo más grave.
- **HU-7:** Como administrador, quiero ver el total de casos de un permiso de edificación, filtrado por ese permiso, para entender el estado completo del proyecto.

## 4. Requisitos funcionales

Cada requisito tiene su criterio de aceptación en notación EARS.

### 4.1 Notificaciones de fotos

- **RF-1: Aviso por foto.** Cuando un propietario envía una foto desde la aplicación web, el sistema debe notificar al administrador.
  *Criterio:* cada foto enviada genera una notificación separada, sin agruparlas.
- **RF-2: Aviso en pantalla.** Cuando se crea una notificación y el panel del administrador está abierto, el sistema debe mostrarla durante 10 segundos.
  *Criterio:* la notificación desaparece sola a los 10 segundos y no requiere acción.
- **RF-3: Bandeja.** El sistema debe guardar cada notificación en una bandeja de mensajes del administrador.
  *Criterio:* una notificación que ya no se mostró en pantalla sigue visible en la bandeja.
- **RF-4: Ir a la falla.** Cuando el administrador selecciona una notificación de la bandeja, el sistema debe mostrar la falla asociada.
  *Criterio:* la falla abierta corresponde a la foto que originó la notificación.

### 4.2 Verificación de fotos

- **RF-5: Foto del problema.** Cuando el administrador revisa la foto del problema, el sistema debe permitirle aprobarla o rechazarla.
  *Criterio:* la foto queda con estado aprobada o rechazada, y la decisión queda registrada.
- **RF-6: Foto "después".** Cuando el administrador revisa la foto "después" que sube el propietario tras la reparación, el sistema debe permitirle aprobarla o rechazarla.
  *Criterio:* la foto queda con estado aprobada o rechazada, y la decisión queda registrada.
- **RF-7: Motivo obligatorio.** Cuando el administrador rechaza una foto, el sistema debe exigir un motivo antes de confirmar el rechazo.
  *Criterio:* si el motivo está vacío, el sistema no confirma el rechazo.
- **RF-8: Nueva foto.** Cuando se confirma un rechazo, el sistema debe avisar al propietario y pedirle una nueva foto.
  *Criterio:* el propietario recibe el aviso con el motivo, y la falla vuelve a estado pendiente de foto.
- **RF-9: Foto "después" obligatoria para el acta.** Mientras la foto "después" de una falla no esté aprobada, el sistema no debe permitir generar el acta de esa falla.
  *Criterio:* el botón de generar acta aparece deshabilitado hasta que la foto "después" esté aprobada.

### 4.3 Propuesta y aprobación del subcontratista

- **RF-10: Propuesta del agente.** Cuando una foto del problema está aprobada, el sistema debe mostrar al administrador la propuesta del agente: tipo de falla, riesgo de escalamiento y subcontratista recomendado.
  *Criterio:* la propuesta muestra los tres datos y el administrador puede verla antes de decidir.
- **RF-11: Aprobar la propuesta.** Cuando el administrador aprueba la propuesta, el sistema debe asignar la falla al subcontratista recomendado.
  *Criterio:* ninguna falla queda asignada sin aprobación explícita del administrador.
- **RF-12: Rechazar el subcontratista.** Cuando el administrador rechaza al subcontratista recomendado, el sistema debe ofrecer dos acciones: volver a llamar al mismo subcontratista, o pedir al agente el siguiente mejor subcontratista.
  *Criterio:* ambas acciones están disponibles tras el rechazo.
- **RF-13: Sin alternativa.** Si no existe un siguiente mejor subcontratista, entonces el sistema debe deshabilitar la opción de pedirlo y permitir solo volver a llamar al mismo subcontratista.
  *Criterio:* la opción aparece deshabilitada, con la razón visible, y la acción de volver a llamar al mismo subcontratista sigue activa.
- **RF-14: Nueva propuesta.** Cuando el administrador pide el siguiente mejor subcontratista, el sistema debe mostrar la nueva propuesta del agente para aprobación.
  *Criterio:* la nueva propuesta no se asigna hasta que el administrador la apruebe.

### 4.4 Datos de la falla

- **RF-15: Fecha de reporte.** El sistema debe registrar la fecha en que se reportó cada falla.
  *Criterio:* toda falla nueva tiene fecha de reporte.
- **RF-16: Plazo de solución.** Cuando el agente asigna una falla, el sistema debe proponer un plazo de solución, y el administrador debe poder modificarlo.
  *Criterio:* el plazo propuesto aparece en la asignación y el administrador puede cambiarlo.
- **RF-17: Cantidad de propietarios afectados.** El sistema debe registrar, para cada falla, cuántos propietarios afectados tiene.
  *Criterio:* el dato aparece en el detalle de la falla y se puede consultar.
- **RF-18: Propietarios por falla.** El sistema debe poder indicar qué propietarios están afectados por cada falla.
  *Criterio:* desde una falla se llega a la lista de propietarios afectados, y desde un propietario se llega a sus fallas.
- **RF-19: Categoría.** El sistema debe clasificar cada falla en una de las categorías del catálogo aprobado: cerámicas o puertas.
  *Criterio:* ninguna falla queda sin categoría dentro de esta etapa.

### 4.5 Acta

- **RF-20: Generar acta por fallo.** Cuando el administrador lo solicita, el sistema debe generar la ficha técnica de no conformidad y orden de reparación de una falla (acta por fallo).
  *Criterio:* la ficha incluye solo esa falla, y solo puede generarse cuando la falla está cerrada.
- **RF-21: Contenido de la ficha.** El sistema debe incluir en la ficha las secciones del Anexo A: encabezado y trazabilidad, inmueble y partes, hallazgo, percepción activa, causa raíz y cruce documental, encuadre legal, plan de acción, cierre y firmas.
  *Criterio:* la ficha contiene todas las secciones del Anexo A. Cada campo que el sistema aún no puede obtener aparece como "pendiente", no vacío.
- **RF-22: Historial del acta.** Cuando se genera un acta, el sistema debe guardarla en el historial de la falla.
  *Criterio:* cada acta generada queda asociada a su falla y su fecha.

### 4.6 Alertas por permiso de edificación

- **RF-23: Conteo de propietarios.** El sistema debe contar, por permiso de edificación, los propietarios distintos que tienen al menos una falla no resuelta, sin importar la categoría.
  *Criterio:* un propietario con varias fallas no resueltas suma una sola vez; una falla de cerámica y una de puerta del mismo permiso suman en el mismo conteo.
- **RF-24: Generar alertas por umbral.** Cuando el conteo de propietarios de un permiso de edificación es igual o superior a 4, o igual o superior a 6, el sistema debe generar una alerta de ese umbral.
  *Criterio:* hay una alerta por cada umbral y cada permiso, y se muestra con el aviso de RF-2 y la bandeja de RF-3. La alerta de 4 y la de 6 son alertas distintas.
- **RF-25: Orden por riesgo.** El sistema debe mostrar las alertas ordenadas por riesgo de escalamiento, de mayor a menor.
  *Criterio:* una alerta de riesgo alto aparece antes que una de riesgo medio, y esta antes que una de riesgo bajo.
- **RF-26: Mostrar más.** Cuando el administrador pulsa "mostrar más", el sistema debe agregar 10 alertas a la lista.
  *Criterio:* la lista inicial muestra 10 alertas; cada pulsación agrega 10 más, hasta mostrar todas.

### 4.7 Total de casos por permiso

- **RF-27: Pestaña de casos.** El sistema debe ofrecer una pestaña con el total de casos, sin distinguir la categoría.
  *Criterio:* la pestaña cuenta cerámicas y puertas juntas.
- **RF-28: Filtro por permiso.** La pestaña de casos debe permitir filtrar por permiso de edificación.
  *Criterio:* al elegir un permiso, la lista y el total muestran solo los casos de ese permiso.

### 4.8 Historial de alertas

- **RF-29: Historial de alertas.** El sistema debe mantener un historial de todas las alertas generadas, sin borrarlas aunque el conteo de propietarios baje.
  *Criterio:* una alerta generada sigue visible en el historial aunque se resuelvan fallas y el conteo baje.

### 4.9 Revisión manual por rechazos y fecha real

- **RF-30: Etiqueta de revisión manual.** Cuando una falla acumula 3 rechazos de servicio (RF-34), el sistema debe crear en esa falla una etiqueta que indique "requiere revisión manual".
  *Criterio:* la etiqueta aparece en la falla y su creación queda registrada en el historial. La etiqueta se quita cuando la falla se soluciona. La falla sigue su flujo normal; no se bloquea.
- **RF-31: Prioridad en la tabla.** Mientras una falla tenga la etiqueta de revisión manual, el sistema debe mostrarla antes que las demás en la tabla de fallas.
  *Criterio:* las fallas etiquetadas aparecen al inicio de la tabla.
- **RF-32: Filtro por rechazos.** El sistema debe ofrecer en la tabla de fallas un filtro que ordene las fallas por número de rechazos.
  *Criterio:* al elegir el filtro, las fallas se ordenan por número de rechazos, de mayor a menor.
- **RF-33: Fecha real de solución.** Cuando el administrador aprueba la foto "después", el sistema debe registrar la fecha real de solución de la falla.
  *Criterio:* la falla queda resuelta con esa fecha, y la fecha queda separada del plazo de solución de RF-16.
- **RF-34: Rechazo de servicio.** Cuando el administrador rechaza la foto "después" porque considera que el servicio no se cumplió, el sistema debe registrar un rechazo de servicio en la falla, con su motivo.
  *Criterio:* solo los rechazos de servicio cuentan para la etiqueta de RF-30. Rechazar la foto inicial no cuenta.
- **RF-35: Contadores por permiso.** El sistema debe mostrar, por permiso de edificación, dos contadores: el número de fallas no resueltas, y la falla que afecta a más propietarios, con su cantidad.
  *Criterio:* ambos contadores se actualizan al crear una falla o al resolverla.
- **RF-36: Estado del caso.** El sistema debe mostrar el estado de cada falla con uno de estos valores: Detectado, Requiere más evidencia, En diagnóstico, En reparación, Cerrado conforme.
  *Criterio:* cada falla muestra exactamente uno de esos estados en todo momento.
- **RF-37: Severidad y plazo.** El sistema debe clasificar cada falla por severidad, con su plazo de reparación: crítica (24 horas), alta (7 días), media (15 días) o estética (30 días).
  *Criterio:* el plazo de la severidad sirve de referencia para el plazo de solución de RF-16.
- **RF-38: Reapertura.** Cuando la resolución final de la ficha es "Rechazado", el sistema debe reabrir el folio de la falla.
  *Criterio:* la reapertura queda registrada en el historial con su motivo.

## 5. Requisitos no funcionales

- **RNF-1: Trazabilidad.** Cuando el administrador aprueba, rechaza, asigna o genera un acta, el sistema debe registrar la acción en el historial de la falla.
  *Criterio:* cada acción deja registro con fecha y administrador.
- **RNF-2: Idioma.** El panel debe mostrar todos sus textos en español.
  *Criterio:* ningún texto visible está en otro idioma.
- **RNF-3: Sesión simulada.** Mientras la demo no tenga inicio de sesión, el panel debe mostrar la sesión activa en la esquina superior izquierda.
  *Criterio:* la sesión visible corresponde a administrador cuando se usa este panel.
- **RNF-4: Tiempo de aviso.** El aviso de una foto nueva debe aparecer en el panel en un máximo de 10 segundos desde que el propietario la envía.
  *Criterio:* en la demo, el aviso aparece dentro de ese plazo.

## 6. Casos límite

- **Rechazos repetidos:** una falla puede recibir varios rechazos. Cada rechazo exige motivo y nueva foto (RF-7 y RF-8). Al tercero, la falla recibe la etiqueta de revisión manual (RF-30). No hay límite de rechazos que bloquee la falla.
- **Conteo que baja:** si se resuelven fallas y el número de propietarios de un permiso baja, la alerta generada se mantiene en el historial (RF-29).
- **Sin alternativa de subcontratista:** la opción de pedir el siguiente mejor queda deshabilitada (RF-13).
- **Permiso sin fallas:** la pestaña de casos muestra total 0 y no genera alertas.
- **Aviso con el panel cerrado:** la notificación se guarda en la bandeja y no se muestra en pantalla (RF-2 y RF-3).
- **Falla sin foto aprobada:** no tiene propuesta de subcontratista ni se puede asignar.

## 7. Fuera de alcance

- Crear usuarios y contraseñas. Queda fuera por ahora: la opción se oculta en el panel y no se implementa en la demo.
- Inicio de sesión y autenticación real. La demo simula la sesión.
- Avisos a subcontratistas por WhatsApp o Telegram. La orden por correo está en la [spec 003](../003-correo-subcontratista/spec.md).
- Vista del propietario y su flujo de carga de fotos. Es una especificación aparte.
- Categorías distintas de cerámicas y puertas.
- Diseño de datos, arquitectura y proveedores de IA. Irán en el plan técnico.

## 8. Criterios de finalización

- Cada requisito RF y RNF tiene su criterio de aceptación verificado.
- En la demo, el administrador puede: recibir el aviso de una foto, verla en la bandeja, aprobar o rechazar fotos, aprobar o reasignar subcontratistas, generar el acta de una falla resuelta, ver las alertas ordenadas por riesgo con "mostrar más" de 10 en 10, y filtrar la pestaña de casos por permiso.
- Cada acción del administrador aparece en el historial de la falla.
- Las preguntas marcadas como [NECESITA ACLARACIÓN] están resueltas o explícitamente aceptadas como supuestos.

## 9. Dudas abiertas

Ninguna. Todas las dudas de la versión anterior quedaron resueltas.

## Anexo A: Campos de la ficha por fallo

Fuente: "Ficha técnica de no conformidad y orden de reparación (acta por fallo)", formato indicado por el equipo.

- **Encabezado y trazabilidad:** folio único de la falla; folio del acta de entrega vinculada, o N/A; fecha y hora de detección; etapa del ciclo (pre-entrega, entrega o postventa); estado del caso.
- **01 Inmueble y partes:** inmobiliaria o constructora con RUT; proyecto, dirección y comuna; unidad afectada; propietario con RUT y contacto; inspector o responsable técnico con RUT y cargo; recepción definitiva DOM (número y fecha); inscripción en el Conservador de Bienes Raíces (fecha).
- **02 Hallazgo:** recinto; elemento constructivo o partida; especialidad responsable; descripción del defecto; severidad y plazo.
- **03 Percepción activa (visión computacional):** clasificación visual; medición automática (ancho, largo, ángulo); objeto de referencia de escala; evidencias visuales (foto macro, foto de plano abierto, foto térmica); validación de evidencia suficiente o repregunta; nivel de confianza.
- **04 Causa raíz y cruce documental:** cruce con planos; cruce con especificaciones técnicas; hipótesis principal de causa; descarte de exclusiones de garantía; verificación recomendada en terreno.
- **05 Encuadre legal:** categoría legal aplicable; procedencia de garantía; base de cómputo; fecha límite de garantía; días restantes antes de la prescripción.
- **06 Plan de acción:** medida de contención inmediata; acción correctiva definitiva; especialista o contratista asignado; plazo comprometido; fecha programada.
- **07 Cierre:** fecha de reparación efectiva; evidencia visual "después"; resolución final (cerrado conforme o rechazado); observaciones del propietario.
- **Firmas:** representante de la inmobiliaria o postventa (nombre, RUT, fecha); propietario, en conformidad de la reparación (nombre, RUT, fecha).
