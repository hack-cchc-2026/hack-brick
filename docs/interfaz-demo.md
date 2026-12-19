# Interfaz de la demo

**Estado:** especificación aprobada por el equipo, implementada.

## Sesión simulada

- La demo no tiene login ni JWT. La autenticación se simula.
- La esquina superior izquierda muestra la sesión activa: nombre y rol de quien actúa en ese momento.

## Cambio de rol

- En la esquina inferior derecha hay un switch con forma de flecha o símbolo, de fondo transparente.
- Cada clic alterna entre la vista de propietario y la de administrador.
- Cada cambio tiene una animación: la flecha gira como una ruleta, siempre en sentido horario (hacia la derecha).
- Al terminar la animación, la esquina superior izquierda muestra la nueva sesión.

## Notificaciones al administrador

- Cada foto enviada desde la app web genera una notificación para el administrador.
- En el panel del administrador, la notificación aparece como mensaje durante 10 segundos.
- Todas las notificaciones se guardan en una bandeja de mensajes dentro del panel del administrador.

## Fuera de esta especificación

- Los avisos a subcontratistas (WhatsApp, Telegram o Gmail) son otra funcionalidad y tienen su propia spec.

## Estilo visual

- **Colores:** solo la paleta del equipo, definida como variables al inicio de `frontend/src/estilos.css`. Terracota para la acción principal y el riesgo alto; carbón para la barra y la captura de la foto; arenas para los fondos.
- **Animaciones:** la única es el giro al cambiar de rol. No agregar otras.
- **Administrador:** barra lateral con la sesión arriba a la izquierda. La foto y la decisión se ven juntas.
- **Avisos:** abajo a la derecha, para no tapar la decisión.
- **Guías:** las skills de `.claude/skills`, en especial `emil-design-eng`, `apple-design` y `mobile-native`.
