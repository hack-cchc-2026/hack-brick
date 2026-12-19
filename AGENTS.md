# AGENTS.md — BrickIA

## Proyecto
Aplicación para gestionar observaciones de postventa residencial en Chile.
- Frontend: Vite + React.
- Backend: FastAPI.
- Base de datos y almacenamiento: Supabase. El esquema se define durante el desarrollo, según la documentación del proyecto.
- Toda interacción con la base de datos y el almacenamiento pasa por el backend.
- Los principios no negociables están en `docs/constitution.md`.

## Alcance
- La etapa del producto es siempre `postventa`; no introducir alcances ajenos.
- En esta etapa solo se atienden cerámicas y errores en puertas, las fallas más frecuentes.
- El único semáforo considerado es el riesgo de escalamiento. No se usa el riesgo de repetición.
- Roles de vista: propietario (sube fotos de sus fallas) y administrador (verifica, aprueba, genera el acta y crea usuarios y contraseñas).
- Flujo: el propietario sube fotos de la falla; el agente identifica la falla con el catálogo de `docs/catalogo-fallas.md` y propone, consultando la tabla de subcontratistas en Supabase, el subcontratista más indicado; el administrador aprueba la propuesta.
- Subcontratistas: no tienen acceso a la aplicación. Existe una tabla de subcontratistas en Supabase, que el agente usa para determinar el mejor; su diseño se define durante el desarrollo.
- Umbrales: la alerta se genera con 4 propietarios afectados por una misma falla en un mismo conjunto, para prevenir. La demanda colectiva requiere 6 propietarios afectados (Ley 20.443).
- Cada foto enviada desde la app web notifica al administrador: aparece 10 segundos en su panel y queda en una bandeja de mensajes.
- Avisos a subcontratistas, en este orden: WhatsApp; si falla, Telegram; en última instancia, Gmail. Telegram está pendiente de confirmar, porque antes se dijo que no se usaría.

## Comandos
- Frontend: `Set-Location frontend; npm.cmd run dev`
- Build frontend: `Set-Location frontend; npm.cmd run build`
- Tests backend: `Set-Location backend; .\.venv\Scripts\python.exe -m unittest discover -s tests -v`
- Backend: `Set-Location backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload`

Los comandos aplican cuando existan `frontend/` y `backend/` en el repositorio.

## Estilo
- Mantén módulos pequeños, responsabilidades claras y tipos explícitos en Python.
- Todo el código va en español: identificadores, nombres de tablas y columnas, comentarios, mensajes de interfaz y errores de API.
- Conserva los patrones y el formato existentes.

## Reglas
- Consulta `docs/constitution.md` antes de diseñar o modificar cualquier parte del sistema, y respeta sus seis principios.
- Antes de implementar, consulta las especificaciones de `docs/`; toda funcionalidad nace de una spec.
- Los contratos de la API se documentan en `docs/`; el cliente del frontend vive en `frontend/src/api/` y debe respetar esos contratos.
- No hay login ni JWT en la demo: la autenticación se simula. La esquina superior izquierda muestra la sesión activa; ver `docs/interfaz-demo.md`.
- No pongas claves ni acceso directo a Supabase en el frontend; nunca publiques secretos.
- Toda transición o edición de observación debe quedar en su historial.
- Asignar y cerrar requiere acción humana explícita; la IA solo propone.
- Coordina cambios de modelos ORM con el esquema SQL de Supabase en el mismo cambio.
- Trabaja por módulo y evita editar simultáneamente archivos compartidos.

## Convenciones de Git
- Sigue Gitflow: usa `main`, `develop` y ramas `feature/`, `release/` o `hotfix/`.
- Excepción única: el reinicio inicial del repositorio se hizo directamente en `main`, con aprobación explícita. Desde ahí, todo cambio pasa por ramas de Gitflow.
- `develop` se reinició desde `main`. Las ramas nuevas se crean desde `develop`.
- Escribe commits con Conventional Commits: `<tipo>(alcance): descripción`, con la descripción en español.
- No hagas merge ni subas cambios automáticamente; solicita aprobación explícita.
- Nunca uses `git push --force` ni variantes para sobrescribir cambios remotos.

## Al terminar cualquier tarea
- Ejecuta las pruebas o builds pertinentes y comunica su resultado.
- Resume los archivos y contratos afectados; no declares integración real sin probarla.
