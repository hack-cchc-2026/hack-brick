"""Ficha técnica de no conformidad (acta por fallo) en PDF."""
from datetime import date, datetime
from io import BytesIO
from uuid import uuid4
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor, white
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app import almacenamiento
from app.bd import transaccion
from app.dominio import reglas
from app.dominio.catalogo import CATALOGO
from app.errores import NoExiste
from app.servicios.fallas import CHILE, hoy
from app.servicios.registros import ADMINISTRADOR, anotar

PENDIENTE = "Pendiente"
TINTA, GRIS, LINEA = HexColor("#252629"), HexColor("#565759"), HexColor("#E8D9CC")
_base = ParagraphStyle("base", fontName="Helvetica", fontSize=8.5, leading=11, textColor=TINTA)
_etiqueta = ParagraphStyle("etiqueta", parent=_base, textColor=GRIS)
_titulo = ParagraphStyle("titulo", parent=_base, fontName="Helvetica-Bold", fontSize=15, leading=19)
_seccion = ParagraphStyle("seccion", parent=_base, fontName="Helvetica-Bold", fontSize=9, textColor=white)
SEVERIDADES = {
    "critica": "Crítica (24 horas)",
    "alta": "Alta (7 días)",
    "media": "Media (15 días)",
    "estetica": "Estética (30 días)",
}
COMPARACIONES = {"resuelto": "Defecto resuelto", "persiste": "Persiste", "no_concluyente": "No concluyente"}
Campos = list[tuple[str, object]]


def _fecha(valor: date | datetime | None, con_hora: bool = False) -> str:
    if valor is None:
        return PENDIENTE
    if isinstance(valor, datetime):
        valor = valor.astimezone(CHILE)
    return valor.strftime("%d/%m/%Y - %H:%M" if con_hora else "%d/%m/%Y")


def _bloque(titulo: str, campos: Campos) -> KeepTogether:
    filas = [[Paragraph(titulo, _seccion), ""]]
    filas += [[Paragraph(n, _etiqueta), Paragraph(escape(str(v or PENDIENTE)), _base)] for n, v in campos]
    tabla = Table(filas, colWidths=[58 * mm, 116 * mm])
    tabla.setStyle(
        TableStyle(
            [
                ("SPAN", (0, 0), (1, 0)),
                ("BACKGROUND", (0, 0), (1, 0), TINTA),
                ("LINEBELOW", (0, 1), (-1, -1), 0.4, LINEA),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    return KeepTogether([tabla, Spacer(1, 4 * mm)])


def _imagen(ruta: str, titulo: str) -> list:
    imagen = Image(BytesIO(almacenamiento.leer(ruta)))
    escala = min(80 * mm / imagen.imageWidth, 65 * mm / imagen.imageHeight)
    imagen.drawWidth, imagen.drawHeight = imagen.imageWidth * escala, imagen.imageHeight * escala
    return [imagen, Paragraph(titulo, _etiqueta)]


def _ultima(fotos: list[dict], tipo: str) -> dict | None:
    return next((f for f in reversed(fotos) if f["tipo"] == tipo and f["estado"] == "aprobada"), None)


def _secciones(d: dict, fotos: list[dict]) -> list[tuple[str, Campos]]:
    analisis: dict = d["analisis"] or {}
    tipo = CATALOGO[d["codigo"]]
    despues = _ultima(fotos, "despues") or {}
    comparacion: dict = despues.get("comparacion") or {}
    limite = reglas.vencimiento_garantia(d["inscripcion_cbr_fecha"]) if d["inscripcion_cbr_fecha"] else None
    vigente = limite and d["fecha_reporte"].astimezone(CHILE).date() <= limite
    evidencias = [f"Foto {f['id']} ({'problema' if f['tipo'] == 'problema' else 'después'})" for f in fotos]
    recepcion = f"{d['recepcion_dom_numero'] or PENDIENTE} - {_fecha(d['recepcion_dom_fecha'])}"

    def propuesta(valor: str | None) -> str | None:
        return f"{valor} (propuesta del agente)" if valor else None

    validacion = None
    if analisis:
        validacion = "Evidencia suficiente" if analisis["evidencia_suficiente"] else analisis["observacion_foto"]
    visual = None
    if despues:
        resultado = propuesta(COMPARACIONES.get(comparacion.get("resultado", "")))
        visual = ". ".join(filter(None, [f"Foto {despues['id']}", resultado]))

    return [
        ("Encabezado y trazabilidad", [
            ("Folio del fallo", d["folio"]),
            ("Folio acta de entrega vinculada", "N/A"),
            ("Fecha y hora de detección", _fecha(d["fecha_reporte"], True)),
            ("Etapa del ciclo", "Postventa"),
            ("Estado del caso", d["estado"]),
        ]),
        ("Sección 01: Identificación del inmueble y partes", [
            ("Inmobiliaria / constructora y RUT", f"{d['inmobiliaria']} - {d['inmobiliaria_rut']}"),
            ("Proyecto y dirección", f"{d['proyecto']}, {d['direccion']}, {d['comuna']}"),
            ("Permiso de edificación", d["permiso"]),
            ("Unidad afectada", d["unidad"]),
            ("Propietario", f"{d['propietario']} - {d['rut']} - {d['contacto']}"),
            ("Inspector / responsable técnico", PENDIENTE),
            ("Recepción definitiva DOM", recepcion),
            ("Inscripción en Conservador (CBR)", _fecha(d["inscripcion_cbr_fecha"])),
        ]),
        ("Sección 02: Ubicación y descripción del hallazgo", [
            ("Recinto afectado", d["recinto"]),
            ("Elemento constructivo", propuesta(analisis.get("elemento"))),
            ("Especialidad responsable", "Cerámicas" if tipo.categoria == "ceramicas" else "Puertas"),
            ("Tipo de falla", f"{tipo.codigo} {tipo.nombre}"),
            ("Descripción del defecto", propuesta(analisis.get("descripcion")) or d["descripcion"]),
            ("Severidad / urgencia", SEVERIDADES[d["severidad"]]),
            ("Propietarios afectados", d["afectados"]),
        ]),
        ("Sección 03: Percepción activa y visión computacional", [
            ("Clasificación visual", propuesta(analisis.get("codigo"))),
            ("Medición automática", PENDIENTE),
            ("Objeto de referencia de escala", PENDIENTE),
            ("Evidencia visual capturada", ", ".join(evidencias)),
            ("Validación de evidencia", validacion),
            ("Confianza del modelo", (analisis.get("confianza") or "").capitalize()),
        ]),
        ("Sección 04: Análisis de causa raíz y cruce documental", [
            ("Cruce con planos", PENDIENTE),
            ("Cruce con especificaciones técnicas", PENDIENTE),
            ("Hipótesis principal de causa", propuesta(analisis.get("causa_probable"))),
            ("Descarte de exclusiones de garantía", PENDIENTE),
            ("Verificación recomendada en terreno", propuesta(analisis.get("verificacion_terreno"))),
        ]),
        ("Sección 05: Encuadre legal y garantía (art. 18 LGUC)", [
            ("Categoría legal aplicable", "Terminaciones (3 años)"),
            ("Procedencia de garantía", limite and f"{'Procede' if vigente else 'No procede'}, sujeto a revisión legal"),
            ("Base de cómputo legal", "Desde inscripción CBR (3 años)"),
            ("Fecha límite de garantía", _fecha(limite)),
            ("Días restantes", limite and f"{max(0, (limite - hoy()).days)} días"),
        ]),
        ("Sección 06: Plan de acción y reparación", [
            ("Medida de contención inmediata", propuesta(analisis.get("contencion"))),
            ("Acción correctiva definitiva", propuesta(analisis.get("accion_correctiva"))),
            ("Contratista asignado", d["subcontratista"]),
            ("Plazo comprometido", _fecha(d["plazo_solucion"])),
            ("Fecha programada de ejecución", PENDIENTE),
        ]),
        ("Sección 07: Verificación de cierre y conformidad", [
            ("Fecha de reparación efectiva", _fecha(d["fecha_solucion"])),
            ("Evidencia visual «después»", visual),
            ("Resolución final", "Cerrado conforme"),
            ("Rechazos de servicio previos", str(d["rechazos_servicio"])),
            ("Observaciones del propietario", despues.get("comentario") or "Sin observaciones"),
        ]),
    ]


def construir(d: dict, fotos: list[dict]) -> bytes:
    contenido: list = [
        Paragraph("Ficha técnica de no conformidad y orden de reparación", _titulo),
        Paragraph("Acta por fallo. BrickIA, postventa residencial", _etiqueta),
        Spacer(1, 4 * mm),
        *[_bloque(titulo, campos) for titulo, campos in _secciones(d, fotos)],
    ]
    pares = ((_ultima(fotos, "problema"), "Foto del problema"), (_ultima(fotos, "despues"), "Foto «después»"))
    celdas = [_imagen(foto["ruta"], titulo) for foto, titulo in pares if foto]
    if celdas:
        contenido.append(KeepTogether([Table([celdas], hAlign="LEFT"), Spacer(1, 4 * mm)]))
    linea = "Nombre: ______________________________  RUT: __________________  Fecha: ______________"
    firmas: list = []
    for parte in ("Firma representante inmobiliaria / postventa", "Firma propietario (conformidad de reparación)"):
        firmas += [Paragraph(f"<b>{parte}</b>", _base), Spacer(1, 7 * mm), Paragraph(linea, _base), Spacer(1, 7 * mm)]
    aviso = "Documento generado por BrickIA. No reemplaza la firma ni la validación de las partes."
    contenido.append(KeepTogether([*firmas, Paragraph(aviso, _etiqueta)]))

    def pie(lienzo, documento) -> None:
        lienzo.setFont("Helvetica", 7.5)
        lienzo.setFillColor(GRIS)
        lienzo.drawString(18 * mm, 10 * mm, d["folio"])
        lienzo.drawRightString(192 * mm, 10 * mm, f"Página {documento.page}")

    salida = BytesIO()
    margenes = {"leftMargin": 18 * mm, "rightMargin": 18 * mm, "topMargin": 16 * mm, "bottomMargin": 18 * mm}
    documento = SimpleDocTemplate(salida, pagesize=A4, title=f"Ficha {d['folio']}", author="BrickIA", **margenes)
    documento.build(contenido, onFirstPage=pie, onLaterPages=pie)
    return salida.getvalue()


def generar(falla_id: int) -> int:
    with transaccion() as bd:
        datos = bd.execute(
            """select f.*, p.unidad, p.nombre as propietario, p.rut, p.contacto, p.inscripcion_cbr_fecha,
                      pe.numero as permiso, pe.proyecto, pe.direccion, pe.comuna, pe.inmobiliaria, pe.inmobiliaria_rut,
                      pe.recepcion_dom_numero, pe.recepcion_dom_fecha, s.nombre as subcontratista,
                      (select count(*) from fallas_propietarios x where x.falla_id = f.id) as afectados
                 from fallas f join propietarios p on p.id = f.propietario_id
                 join permisos_edificacion pe on pe.id = f.permiso_id
                 left join subcontratistas s on s.id = f.subcontratista_id where f.id = %s""",
            (falla_id,),
        ).fetchone()
        if not datos:
            raise NoExiste("El caso no existe.")
        reglas.exigir_estado(datos["estado"], reglas.CERRADO)
        fotos = bd.execute("select * from fotos where falla_id = %s order by id", (falla_id,)).fetchall()
    ruta = f"demo/fichas/{datos['folio']}-{uuid4().hex[:8]}.pdf"
    almacenamiento.guardar(ruta, construir(datos, fotos), "application/pdf")
    with transaccion() as bd:
        ficha_id = bd.execute(
            "insert into fichas (falla_id, ruta) values (%s, %s) returning id", (falla_id, ruta)
        ).fetchone()["id"]
        anotar(bd, falla_id, ADMINISTRADOR, "Generó la ficha técnica", datos["folio"])
    return ficha_id
