"""Catálogo de fallas de docs/catalogo-fallas.md."""
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class TipoFalla:
    codigo: str
    nombre: str
    senal: str
    riesgo: str

    @property
    def categoria(self) -> str:
        return "ceramicas" if self.codigo.startswith("CER") else "puertas"

    def como_dict(self) -> dict[str, str]:
        return {**asdict(self), "categoria": self.categoria}


_TIPOS = [
    TipoFalla("CER-01", "Pieza despegada o hueca", "Pieza levantada, junta abierta o sonido hueco al golpear", "medio"),
    TipoFalla("CER-02", "Pieza quebrada o astillada", "Fractura o borde saltado", "bajo"),
    TipoFalla("CER-03", "Pieza con grieta", "Línea fina que recorre la pieza", "medio"),
    TipoFalla("CER-04", "Junta de lechada agrietada o desprendida", "Fisura o falta de material en la junta", "bajo"),
    TipoFalla("CER-05", "Humedad o mancha en cerámica o junta", "Manchas oscuras, eflorescencia o moho", "alto"),
    TipoFalla("CER-06", "Desnivel entre piezas", "Resalto visible entre piezas contiguas", "bajo"),
    TipoFalla("CER-07", "Defecto de fabricación", "Esmalte dañado, o color o tamaño distinto", "bajo"),
    TipoFalla("CER-08", "Juntas irregulares", "Ancho de junta desigual o piezas desalineadas", "bajo"),
    TipoFalla("PUE-01", "Puerta que roza o no cierra", "Roce contra el marco u hoja que no encaja", "bajo"),
    TipoFalla("PUE-02", "Bisagra suelta o dañada", "Tornillos salidos o bisagra torcida", "bajo"),
    TipoFalla("PUE-03", "Cerradura o picaporte defectuoso", "Cerradura que no traba o picaporte flojo", "medio"),
    TipoFalla("PUE-04", "Hoja alabeada o hinchada", "Hoja deformada, chapa despegada o hinchazón", "alto"),
    TipoFalla("PUE-05", "Marco fisurado o despegado del muro", "Grieta o separación entre marco y muro", "medio"),
    TipoFalla("PUE-06", "Rendija excesiva bajo la puerta", "Separación visible entre hoja y piso", "bajo"),
    TipoFalla("PUE-07", "Vidrio o panel agrietado", "Fisura o rotura en vidrio o panel", "medio"),
    TipoFalla("PUE-08", "Pintura o barniz descascarado", "Capa desprendida, sin humedad visible", "bajo"),
]
CATALOGO: dict[str, TipoFalla] = {tipo.codigo: tipo for tipo in _TIPOS}
RECINTOS = ("Baño", "Cocina", "Living-comedor", "Dormitorio", "Logia")
