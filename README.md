# BrickIA

Postventa residencial: el propietario envía la foto de una falla, un agente la analiza y el administrador decide.

## Preparar

Requiere Python 3.12 o superior y Node 22 o superior.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
Copy-Item .env.example .env   # completa las claves
.\.venv\Scripts\python.exe -m app.preparar_bd
cd ..\frontend
npm.cmd install
```

Sin `GEMINI_API_KEY` la aplicación funciona, pero las fotos se clasifican a mano.

## Ejecutar

En dos terminales:

```powershell
cd backend; .\.venv\Scripts\python.exe -m uvicorn app.main:app
cd frontend; npm.cmd run dev
```

Abre http://localhost:5173. La flecha de abajo a la derecha cambia entre propietario y administrador.

## Antes de cada presentación

```powershell
cd backend; .\.venv\Scripts\python.exe -m app.preparar_bd --reiniciar
```

Deja Edificio Demo Sur con 3 propietarios afectados, así la primera foto que envíes dispara la alerta de 4.
Borra todos los casos del esquema `brickia`; no toca otras tablas.

## Pruebas

```powershell
cd backend; .\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Usan un esquema temporal, `brickia_pruebas`, en la misma base.

La demo no tiene autenticación: ejecútala solo en el equipo de la presentación. Más detalles en [docs/plan-demo.md](docs/plan-demo.md).
