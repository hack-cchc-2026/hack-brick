"""Configuración leída de backend/.env."""
import os
import re
from pathlib import Path

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
load_dotenv(RAIZ / ".env")

GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_MODELO: str = os.getenv("GEMINI_MODELO", "gemini-3.8-flash").strip()
GEMINI_RESPALDO: str = os.getenv("GEMINI_RESPALDO", "gemini-3.1-flash-lite").strip()
URL_BD: str = re.sub(r"^postgresql\+\w+://", "postgresql://", os.getenv("DATABASE_URL", "").strip())
# Se acepta también la URL de la API REST: solo importa el servidor.
SUPABASE_URL: str = os.getenv("SUPABASE_URL", "").strip().split("/rest/v1")[0].rstrip("/")
SUPABASE_CLAVE: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "").strip()
BUCKET: str = os.getenv("SUPABASE_STORAGE_BUCKET", "brickia-evidencias").strip()
ESQUEMA_BD: str = os.getenv("ESQUEMA_BD", "brickia").strip()

if not re.fullmatch(r"brickia[a-z0-9_]*", ESQUEMA_BD):
    raise ValueError("ESQUEMA_BD debe empezar con «brickia» y usar solo minúsculas, números y guion bajo.")
