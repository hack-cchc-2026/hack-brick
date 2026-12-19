# Hack&Brick

Repositorio del equipo **Hack&Brick** en el Hack 2026 CChC (18 al 20 de diciembre de 2026).

## Documentación

- [Requerimientos funcionales y no funcionales](./docs/requerimientos.md)
- [Contratos de entrada y salida](./docs/contratos-io.md)

## BrickIA frontend

El frontend React/Vite está en [`frontend/`](./frontend/). Para levantarlo en modo demo:

```powershell
cd frontend
npm install
Copy-Item .env.example .env
npm run dev
```

El modo mock está activo por defecto (`VITE_USE_MOCKS=true`) e incluye cuentas de demo para inspector, postventa y administración. Para conectar con FastAPI, establece `VITE_USE_MOCKS=false`; en desarrollo, el proxy `/api` apunta a `VITE_API_URL` (por defecto `http://localhost:8000`).

## BrickIA backend

El backend requiere Python 3.12+. En Windows PowerShell, desde la raíz del repositorio:

```powershell
py -3.12 -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install --upgrade pip
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Antes de iniciar FastAPI, configura `backend\.env` con una conexión PostgreSQL/Supabase y las credenciales privadas de Storage. Aplica en Supabase SQL Editor `backend\sql\01_schema_rls.sql` y luego `backend\sql\02_seed_demo.sql`. Los usuarios ficticios del seed comparten la clave `BrickIA-Demo-2026!`; reemplázala antes de cualquier entorno no desechable.

El backend es la única capa que accede a PostgreSQL y Storage. El frontend no usa el SDK de Supabase ni claves privadas. En modo conectado, configura `VITE_USE_MOCKS=false` en `frontend\.env`; el proxy de Vite reenvía `/api` al backend local. En producción, el hosting debe configurar un proxy equivalente.

`ENABLE_BACKGROUND_WORKERS=true` inicia Telegram Long Polling y el monitor SLA dentro del `lifespan`. `DEMO_MODE=true` utiliza recordatorio/escalamiento de 30/60 segundos; en producción usa plazos de 24/72 horas según severidad y especialidad. `USE_MOCK_AI=true` activa solo la clasificación simulada; un proveedor de IA/transcripción real aún debe integrarse antes de desactivarlo. El monitor corre en una sola réplica a la vez mediante un advisory lock de PostgreSQL; para ese modo, usa conexión directa o pooler de sesión de Supabase (no el pooler de transacciones). En despliegues distribuidos, conserva esa garantía o separa los workers del proceso HTTP. Telegram requiere `TELEGRAM_BOT_TOKEN` y `telegram_chat_id` reales para entregar mensajes. El bucket de Storage debe ser privado.

Pruebas de dominio del backend:

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

## Trabajo independiente

- Frontend: módulos visuales bajo `frontend\src\modules\`; el contrato HTTP compartido está en `frontend\src\api\services.js`.
- Backend: cada grupo puede trabajar en su endpoint bajo `backend\app\api\endpoints\`, usando los esquemas Pydantic y servicios de dominio existentes.
- Base de datos: coordina cambios de modelos ORM con `backend\sql\01_schema_rls.sql`; cambios de datos demo van en `backend\sql\02_seed_demo.sql`.
- Integración: mantener la etapa `postventa` como alcance del producto, validar con `VITE_USE_MOCKS=false` y no editar credenciales en archivos versionados.
- No repartir tareas editando en paralelo `frontend\src\App.jsx`, `frontend\src\api\services.js` o los archivos de schema/seed: son los puntos compartidos de integración.
