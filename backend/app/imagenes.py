"""Validación y normalización de fotos."""
from io import BytesIO

from PIL import Image, ImageOps, UnidentifiedImageError
from pillow_heif import register_heif_opener

from app.errores import ErrorNegocio

register_heif_opener()

TAMANO_MAXIMO = 10 * 1024 * 1024
LADO_MAXIMO = 1600
FORMATOS = ("JPEG", "PNG", "WEBP", "HEIF")


def normalizar(contenido: bytes) -> bytes:
    """Devuelve un JPEG orientado, reducido y sin metadatos (incluida la ubicación GPS)."""
    if not contenido:
        raise ErrorNegocio("La foto está vacía.")
    if len(contenido) > TAMANO_MAXIMO:
        raise ErrorNegocio("La foto supera los 10 MB.")
    try:
        imagen = Image.open(BytesIO(contenido), formats=FORMATOS)
        imagen = ImageOps.exif_transpose(imagen).convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError) as error:
        raise ErrorNegocio("El archivo no es una foto válida. Usa JPEG, PNG, WebP o HEIC.") from error
    imagen.thumbnail((LADO_MAXIMO, LADO_MAXIMO))
    salida = BytesIO()
    imagen.save(salida, "JPEG", quality=85)
    return salida.getvalue()
