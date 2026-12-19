from datetime import datetime, timezone
from io import BytesIO
from uuid import UUID
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.observacion import Observacion

_NAVY = colors.HexColor("#172b3a")
_TEAL = colors.HexColor("#11756f")
_PALE = colors.HexColor("#eaf7f5")


def _evidence_reference(url: str, label: str) -> str:
    if url.startswith(("https://", "http://")):
        return f'<link href="{escape(url)}" color="#11756f">{label}</link>'
    return escape(url)


def generate_acta_pdf(
    *,
    edificio: str,
    departamento: str,
    observaciones: list[Observacion],
    evidence_urls: dict[UUID, tuple[str, str]] | None = None,
    fecha: datetime | None = None,
) -> bytes:
    buffer = BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=17 * mm,
        leftMargin=17 * mm,
        topMargin=19 * mm,
        bottomMargin=18 * mm,
        title=f"Acta de Entrega - {departamento}",
        author="BrickIA",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="BrickTitle", parent=styles["Title"], textColor=_NAVY, alignment=TA_CENTER, fontSize=20, leading=24, spaceAfter=5))
    styles.add(ParagraphStyle(name="BrickSubtitle", parent=styles["Normal"], textColor=colors.HexColor("#63727a"), alignment=TA_CENTER, fontSize=9, spaceAfter=16))
    styles.add(ParagraphStyle(name="BrickSection", parent=styles["Heading2"], textColor=_TEAL, fontSize=12, leading=15, spaceBefore=11, spaceAfter=7))
    styles.add(ParagraphStyle(name="BrickSmall", parent=styles["BodyText"], fontSize=7.5, leading=10))

    generated_at = fecha or datetime.now(timezone.utc)
    story = [
        Paragraph("ACTA DE ENTREGA", styles["BrickTitle"]),
        Paragraph(f"{escape(edificio)} · {escape(departamento)} · {generated_at.astimezone().strftime('%d-%m-%Y')}", styles["BrickSubtitle"]),
        Paragraph("Resumen de observaciones y trazabilidad", styles["BrickSection"]),
    ]

    rows = [[
        Paragraph("<b>Estado</b>", styles["BrickSmall"]),
        Paragraph("<b>Recinto / especialidad</b>", styles["BrickSmall"]),
        Paragraph("<b>Observación</b>", styles["BrickSmall"]),
        Paragraph("<b>Evidencias</b>", styles["BrickSmall"]),
    ]]
    for item in observaciones:
        evidence = (evidence_urls or {}).get(item.id)
        before_ref = evidence[0] if evidence else item.foto_antes_path or "Sin evidencia"
        after_ref = evidence[1] if evidence else item.foto_despues_path or "Sin evidencia"
        before_link = _evidence_reference(before_ref, "Abrir")
        after_link = _evidence_reference(after_ref, "Abrir")
        rows.append([
            Paragraph(escape(item.estado.replace("_", " ")), styles["BrickSmall"]),
            Paragraph(
                f"{escape(item.recinto.nombre)}<br/>{escape(item.especialidad or 'Sin especialidad')}",
                styles["BrickSmall"],
            ),
            Paragraph(
                f"<b>{escape(item.categoria or 'Observación')}</b><br/>{escape(item.descripcion or '')}",
                styles["BrickSmall"],
            ),
            Paragraph(
                f"Antes: {before_link}<br/>Después: {after_link}",
                styles["BrickSmall"],
            ),
        ])

    table = Table(rows, colWidths=[22 * mm, 37 * mm, 72 * mm, 42 * mm], repeatRows=1, hAlign="LEFT")
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), _PALE),
        ("TEXTCOLOR", (0, 0), (-1, 0), _NAVY),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#d8e0e2")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    story.append(table)
    story.extend([
        Paragraph("Garantías resumidas · Art. 18 LGUC", styles["BrickSection"]),
        Paragraph(
            "Estructura: 10 años · Instalaciones: 5 años · Terminaciones: 3 años. "
            "La aplicación de garantías debe ser revisada conforme a los antecedentes y normativa vigentes.",
            styles["BodyText"],
        ),
        Paragraph("Manual de uso y mantención del propietario", styles["BrickSection"]),
        Paragraph(
            "Ventile periódicamente los recintos para reducir condensación. "
            "Revise periódicamente flexibles y conexiones sanitarias; ante una filtración, "
            "cierre la llave de paso y contacte al servicio correspondiente.",
            styles["BodyText"],
        ),
        Spacer(1, 12 * mm),
        Paragraph(
            "Documento generado por BrickIA para revisión. Este documento no representa una firma "
            "ni aprobación automática y debe ser validado por las personas responsables.",
            styles["BrickSmall"],
        ),
    ])

    def add_page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.setFillColor(colors.HexColor("#74828a"))
        canvas.drawString(17 * mm, 10 * mm, "BrickIA · Calidad y Postventa")
        canvas.drawRightString(A4[0] - 17 * mm, 10 * mm, f"Página {doc.page}")
        canvas.restoreState()

    document.build(story, onFirstPage=add_page_number, onLaterPages=add_page_number)
    return buffer.getvalue()
