# BrickIA

Postventa de viviendas nuevas en Chile. El propietario envía la foto de una falla, un agente de IA la analiza y el administrador decide: aprueba, asigna la reparación, la valida y genera la ficha técnica.

Cuando 4 propietarios de un mismo permiso de edificación tienen fallas sin resolver, BrickIA avisa. Vuelve a avisar con 6, el umbral de demanda colectiva de la Ley 20.443.

Proyecto del equipo Hack&Brick para el Hack 2026 CChC. En esta etapa cubre cerámicas y puertas.

## Cómo funciona

1. **El propietario** revisa cada recinto con una guía y envía una foto.
2. **El agente** clasifica la falla con un [catálogo de 16 tipos](docs/catalogo-fallas.md) y sugiere severidad, causa y reparación.
3. **El administrador** recibe la solicitud en unos segundos. Aprueba la foto o pide otra.
4. **El sistema propone un subcontratista** según plazos cumplidos, rechazos y carga de trabajo. El administrador lo aprueba o pide el siguiente. Al aprobarlo, la orden de reparación sale por correo.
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
| `RESEND_API_KEY` | Clave de [Resend](https://resend.com/api-keys) para la orden por correo. Sin ella, se asigna igual y el historial lo indica |
| `CORREO_DESTINO` | Correo que recibe las órdenes. Sin dominio propio, debe ser el de tu cuenta de Resend |
| `CLAVE_ACCESO` | Clave para abrir la app desde otros dispositivos. Vacía, no pide clave |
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

## Publicar en Render

La web y la API van en un solo servicio, definido en `render.yaml` y `Dockerfile`.

1. En [Render](https://dashboard.render.com), elige **New > Blueprint** y conecta este repositorio, rama `develop`.
2. Completa las claves que pide, con los valores de tu `backend\.env`. `CLAVE_ACCESO` debe tener al menos 8 caracteres; sin ella, la app no inicia.
3. Cuando termine, abre en cada dispositivo:
   - Computador: `https://TU-APP.onrender.com/?vista=administrador&clave=TU_CLAVE`
   - Celular: `https://TU-APP.onrender.com/?vista=propietario&clave=TU_CLAVE`

Cada dispositivo recuerda su rol y su unidad al recargar. La flecha cambia de rol en cualquiera de los dos.

El plan gratis se duerme a los 15 minutos sin uso, tarda cerca de un minuto en despertar y tiene poca CPU. Para presentar, cambia `plan` a `0.5c-512mb`. Cada push a `develop` vuelve a publicar.

La versión publicada y la local usan la misma base: `--reiniciar` borra los casos de ambas.

## Sin publicar: celular y computador en la misma WiFi

1. Escribe una `CLAVE_ACCESO` en `backend\.env` e inicia la API.
2. En vez de `npm.cmd run dev`, usa `npm.cmd run red`. Muestra la dirección de red del computador.
3. Con ambos equipos en la misma WiFi, abre:
   - Computador: `http://localhost:5173/?vista=administrador&clave=TU_CLAVE`
   - Celular: `http://DIRECCION_DEL_COMPUTADOR:5173/?vista=propietario&clave=TU_CLAVE`

Si el celular no carga, la WiFi puede estar aislando los dispositivos: comparte internet desde el celular y conecta el computador ahí. La dirección cambia con cada red.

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

- **No hay inicio de sesión.** Quien tenga el enlace puede actuar como administrador. No uses `npm.cmd run red` sin `CLAVE_ACCESO`.
- Los propietarios, proyectos y subcontratistas son ficticios.
- La orden de reparación llega a un solo correo del equipo, no a cada subcontratista.
- Las medidas, el cruce con planos y las especificaciones técnicas aparecen como "Pendiente" en la ficha.

## Documentación

- [Constitución](docs/constitution.md): principios del proyecto
- [Plan técnico](docs/plan-demo.md): estados, API, datos y dependencias
- [Panel del administrador](docs/specs/001-panel-administrador/spec.md) y [vista del propietario](docs/specs/002-vista-propietario/spec.md) y [orden por correo](docs/specs/003-correo-subcontratista/spec.md): especificaciones
- [Interfaz](docs/interfaz-demo.md): cambio de rol, avisos y estilo
- [AGENTS.md](AGENTS.md): reglas para colaborar
