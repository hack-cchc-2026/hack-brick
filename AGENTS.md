# AGENTS.md — BrickIA

## Proyecto
Aplicación para gestionar observaciones de postventa residencial en Chile.
Frontend React/Vite; backend FastAPI con PostgreSQL y Supabase Storage.
Toda interacción con la base de datos y Storage pasa por el backend.

## Comandos
- Frontend: `Set-Location frontend; npm.cmd run dev`
- Build frontend: `Set-Location frontend; npm.cmd run build`
- Tests backend: `Set-Location backend; .\.venv\Scripts\python.exe -m unittest discover -s tests -v`
- Backend: `Set-Location backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app --reload`

## Estilo
- Mantén módulos pequeños, responsabilidades claras y tipos explícitos en Python.
- Conserva los patrones, nombres y formato existentes; mensajes de interfaz en español.
- La etapa del producto es siempre `postventa`; no introducir alcances ajenos.

## Reglas
- Respeta los contratos de `frontend/src/api/services.js` y los esquemas del backend.
- Consulta siempre `docs/contratos-io.md` y `docs/modelos-servicios-apis.md` antes de diseñar o modificar modelos, servicios, APIs o integraciones; mantenlos coherentes cuando cambien contratos o arquitectura.
- No pongas claves ni acceso directo a Supabase en el frontend; nunca publiques secretos.
- Toda transición o edición de observación debe quedar en su historial.
- Asignar y cerrar requiere acción humana explícita; la IA solo propone.
- Coordina cambios de modelos ORM con `backend/sql/01_schema_rls.sql`.
- Trabaja por módulo, evita editar simultáneamente archivos compartidos y commits ajenos.

## Convenciones de Git
- Sigue Gitflow: usa `main`, `develop` y ramas `feature/`, `release/` o `hotfix/`.
- Escribe commits con Conventional Commits: `<tipo>(alcance): descripción`.
- No hagas merge ni subas cambios automáticamente; solicita aprobación explícita.
- Nunca uses `git push --force` ni variantes para sobrescribir cambios remotos.

## Al terminar cualquier tarea
- Ejecuta las pruebas o builds pertinentes y comunica su resultado.
- Resume los archivos y contratos afectados; no declares integración real sin probarla.
