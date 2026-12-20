"""Validación y normalización de fotos."""
import threading
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

from app.errores import ErrorNegocio

register_heif_opener()

TAMANO_MAXIMO = 10 * 1024 * 1024
LADO_MAXIMO = 1600
FORMATOS = ("JPEG", "PNG", "WEBP", "HEIF")
# Una foto de 48 MP ocupa cientos de MB al abrirse: se procesa una a la vez.
_turno = threading.Lock()


def normalizar(contenido: bytes) -> bytes:
    """Devuelve un JPEG orientado, reducido y sin metadatos (incluida la ubicación GPS)."""
    if not contenido:
        raise ErrorNegocio("La foto está vacía.")
    if len(contenido) > TAMANO_MAXIMO:
        raise ErrorNegocio("La foto supera los 10 MB.")
    with _turno:
        return _convertir(contenido)


def _convertir(contenido: bytes) -> bytes:
    try:
        imagen = Image.open(BytesIO(contenido), formats=FORMATOS)
        # Reducir antes de girar y convertir: una foto de 48 MP no cabe varias veces en 512 MB.
        imagen.draft("RGB", (LADO_MAXIMO * 2, LADO_MAXIMO * 2))
        imagen.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
        imagen = ImageOps.exif_transpose(imagen).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise ErrorNegocio("El archivo no es una foto válida. Usa JPEG, PNG, WebP o HEIC.") from error
    salida = BytesIO()
    imagen.save(salida, "JPEG", quality=85)
    return salida.getvalue()
