# BrickIA

Postventa de viviendas nuevas en Chile. El propietario envía la foto de una falla, un agente de IA la analiza y el administrador decide: aprueba, asigna la reparación, la valida y genera la ficha técnica.

Cuando 4 propietarios de un mismo permiso de edificación tienen fallas sin resolver, BrickIA avisa. Vuelve a avisar con 6, el umbral de demanda colectiva de la Ley 20.443.

Proyecto del equipo Hack&Brick para el Hack 2026 CChC. En esta etapa cubre cerámicas y puertas.

## Cómo funciona

1. **El propietario** revisa cada recinto con una guía y envía una foto.
2. **El agente** clasifica la falla con un [catálogo de 16 tipos](docs/catalogo-fallas.md) y sugiere severidad, causa y reparación.
3. **El administrador** recibe la solicitud en unos segundos. Aprueba la foto o pide otra.
4. **El sistema propone un subcontratista** según plazos cumplidos, rechazos y carga de trabajo. El administrador lo aprueba o pide el siguiente.
5. **El propietario** envía la foto "después". El administrador cierra el caso o rechaza el servicio.
6. **Con el caso cerrado**, se genera la ficha en PDF.

La IA solo propone. Asignar y cerrar siempre lo decide una persona.

## Tecnología

| Parte | Herramienta |
|---|---|
| Interfaz | React y Vite |
| API | FastAPI |
| Base de datos y archivos | Supabase (PostgreSQL y Storage) |
| Análisis de fotos | Gemini: `gemini-3.8-flash`, con `gemini-3.1-flash-lite` de respaldo |

## Instalación

Requiere Python 3.12 o superior y Node 22 o superior. Los comandos son para PowerShell, desde la raíz del repositorio.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env
cd ..\frontend
npm.cmd install
```

Completa `backend\.env`:

| Variable | Qué es |
|---|---|
| `GEMINI_API_KEY` | Clave de [Google AI Studio](https://aistudio.google.com/apikey). Sin ella, las fotos se clasifican a mano |
| `GEMINI_MODELO`, `GEMINI_RESPALDO` | Modelos que se consultan. Ya traen un valor |
| `DATABASE_URL` | Conexión a PostgreSQL, con el pooler de sesión de Supabase |
| `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` | Proyecto y clave privada de Storage |
| `SUPABASE_STORAGE_BUCKET` | Bucket privado para fotos y fichas. Debe existir |
| `ESQUEMA_BD` | Esquema de las tablas. Debe empezar con `brickia` |

`.env` no se sube al repositorio. Usa un proyecto de Google con facturación activa si las fotos son de viviendas de otras personas: en el nivel gratuito, Google puede usarlas para mejorar sus productos.

Crea las tablas y los datos de ejemplo:

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.preparar_bd
```

## Ejecución

Cada proceso va en su propia terminal.

```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000
```

```powershell
cd frontend
npm.cmd run dev
```

Abre **http://localhost:5173**. La flecha de abajo a la derecha cambia entre propietario y administrador.

La API lee `.env` solo al iniciar: si cambias una clave, reiníciala.

## Antes de cada presentación

```powershell
cd backend
.\.venv\Scripts\python.exe -m app.preparar_bd --reiniciar
```

**Borra todos los casos** del esquema de BrickIA y carga los de ejemplo. Edificio Demo Sur queda con 3 propietarios afectados, así que la primera foto desde el Depto 401 dispara la alerta de 4.

## Pruebas

```powershell
cd backend
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
cd ..\frontend
npm.cmd run build
```

Las pruebas del flujo usan la base real en un esquema temporal, `brickia_pruebas`, y tardan unos 2 minutos. No consumen Gemini.

## Límites de la demo

- **No hay inicio de sesión.** Quien acceda al servidor puede actuar como administrador. Ejecútala solo en el equipo de la presentación.
- Los propietarios, proyectos y subcontratistas son ficticios.
- No se avisa a los subcontratistas por mensajería.
- Las medidas, el cruce con planos y las especificaciones técnicas aparecen como "Pendiente" en la ficha.

## Documentación

- [Constitución](docs/constitution.md): principios del proyecto
- [Plan técnico](docs/plan-demo.md): estados, API, datos y dependencias
- [Panel del administrador](docs/specs/001-panel-administrador/spec.md) y [vista del propietario](docs/specs/002-vista-propietario/spec.md): especificaciones
- [Interfaz](docs/interfaz-demo.md): cambio de rol, avisos y estilo
- [AGENTS.md](AGENTS.md): reglas para colaborar
