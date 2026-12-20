"""Orden de reparación por correo. La spec está en docs/specs/003-correo-subcontratista."""
import logging
from base64 import b64encode
from html import escape

import httpx

from app import almacenamiento, config
from app.bd import transaccion
from app.dominio.catalogo import CATALOGO
from app.dominio.reglas import SEVERIDADES
from app.errores import ErrorNegocio, ServicioCaido
from app.servicios.agente import en_segundo_plano
from app.servicios.registros import SISTEMA, anotar

registro = logging.getLogger(__name__)
DIRECCION = "https://api.resend.com/emails"
MOTIVOS = {
    401: "La clave de Resend no es válida.",
    403: "Resend no permite este envío. Revisa la clave y que el destino sea el correo de tu cuenta.",
    429: "Se alcanzó el límite de envíos de Resend.",
}
_cliente = httpx.Client(timeout=20)
Campos = list[tuple[str, object]]


def enviar(asunto: str, html: str, texto: str, foto: bytes | None) -> None:
    if not (config.RESEND_API_KEY and config.CORREO_DESTINO):
        raise ServicioCaido("Falta configurar el correo en el servidor.")
    datos: dict = {
        "from": config.CORREO_REMITENTE, "to": [config.CORREO_DESTINO], "subject": asunto, "html": html, "text": texto,
    }
    if foto:
        datos["attachments"] = [
            {"filename": "falla.jpg", "content": b64encode(foto).decode(), "content_id": "falla"}
        ]
    try:
        respuesta = _cliente.post(
            DIRECCION, json=datos, headers={"Authorization": f"Bearer {config.RESEND_API_KEY}"}
        )
    except httpx.HTTPError as error:
        raise ServicioCaido("No hubo respuesta del servicio de correo.") from error
    if respuesta.is_error:
        registro.warning("Resend respondió %s", respuesta.status_code)
        raise ServicioCaido(MOTIVOS.get(respuesta.status_code, "El servicio de correo rechazó el envío."))


def _secciones(d: dict) -> list[tuple[str, Campos]]:
    tipo = CATALOGO[d["codigo"]]
    analisis: dict = d["analisis"] or {}
    # Si el administrador corrigió el tipo, el análisis describe otra falla.
    if analisis.get("codigo") != d["codigo"]:
        analisis = {}
    secciones: list[tuple[str, Campos]] = [
        ("Trabajo", [
            ("Empresa", d["subcontratista"]),
            ("Folio", d["folio"]),
            ("Falla", f"{tipo.codigo} {tipo.nombre}"),
            ("Severidad", SEVERIDADES[d["severidad"]]),
            ("Plazo de solución", f"{d['plazo_solucion']:%d-%m-%Y}"),
            ("Motivo del nuevo llamado", d["motivo_rechazo"]),
        ]),
        ("Lugar y contacto", [
            ("Proyecto", d["proyecto"]),
            ("Dirección", f"{d['direccion']}, {d['comuna']}"),
            ("Unidad y recinto", f"{d['unidad']}, {d['recinto']}"),
            ("Propietario", d["propietario"]),
            ("Contacto", d["contacto"]),
            ("Reportada", f"{d['reportada']:%d-%m-%Y %H:%M}"),
            ("Comentario", d["descripcion"]),
        ]),
        ("Propuesta de la IA, por confirmar en terreno", [
            ("Qué se observa", analisis.get("descripcion")),
            ("Elemento", analisis.get("elemento")),
            ("Causa probable", analisis.get("causa_probable")),
            ("Contención inmediata", analisis.get("contencion")),
            ("Reparación sugerida", analisis.get("accion_correctiva")),
            ("Verificar en terreno", analisis.get("verificacion_terreno")),
        ]),
    ]
    con_datos = [(titulo, [(n, v) for n, v in campos if v]) for titulo, campos in secciones]
    return [(titulo, campos) for titulo, campos in con_datos if campos]


def componer(d: dict, con_foto: bool) -> tuple[str, str, str]:
    """Devuelve asunto, HTML y texto plano."""
    asunto = f"Orden de reparación {d['folio']}: {CATALOGO[d['codigo']].nombre}"
    entrada = f"{d['subcontratista']}: se te asignó esta reparación. Coordina la visita con el propietario."
    cierre = "Cuando termines, el propietario enviará la foto «después». Correo de demostración de BrickIA."
    secciones = _secciones(d)

    texto = "\n\n".join(
        [entrada, *(f"{t}\n" + "\n".join(f"- {n}: {v}" for n, v in campos) for t, campos in secciones), cierre]
    )
    tablas = ""
    for titulo, campos in secciones:
        filas = "".join(
            '<tr><td style="padding:6px 12px 6px 0;color:#565759;vertical-align:top;width:160px">'
            f'{escape(nombre)}</td><td style="padding:6px 0">{escape(str(valor))}</td></tr>'
            for nombre, valor in campos
        )
        tablas += (
            f'<h2 style="font-size:16px;margin:24px 0 4px">{escape(titulo)}</h2>'
            f'<table style="border-collapse:collapse;width:100%;font-size:14px">{filas}</table>'
        )
    imagen = (
        '<img src="cid:falla" alt="Foto de la falla" style="max-width:100%;margin-top:16px">'
        if con_foto else '<p style="color:#565759">Este caso no tiene una foto disponible.</p>'
    )
    html = (
        '<div style="font-family:Arial,sans-serif;color:#252629;max-width:600px;margin:auto">'
        f'<h1 style="font-size:20px">{escape(asunto)}</h1><p>{escape(entrada)}</p>{imagen}{tablas}'
        f'<p style="color:#565759;font-size:13px;margin-top:24px">{escape(cierre)}</p></div>'
    )
    return asunto, html, texto


def enviar_orden(falla_id: int) -> None:
    en_segundo_plano(_enviar_orden, falla_id)


def _foto(ruta: str | None) -> bytes | None:
    try:
        return almacenamiento.leer(ruta) if ruta else None
    except ErrorNegocio:
        return None


def _enviar_orden(falla_id: int) -> None:
    with transaccion() as bd:
        datos = bd.execute(
            """select f.folio, f.codigo, f.severidad, f.plazo_solucion, f.recinto, f.descripcion, f.analisis,
                      f.fecha_reporte at time zone 'America/Santiago' as reportada,
                      p.unidad, p.nombre as propietario, p.contacto, pe.proyecto, pe.direccion, pe.comuna,
                      s.nombre as subcontratista,
                      (select x.ruta from fotos x where x.falla_id = f.id and x.tipo = 'problema'
                          and x.estado = 'aprobada' order by x.id desc limit 1) as foto,
                      (select x.motivo_rechazo from fotos x where x.falla_id = f.id and x.tipo = 'despues'
                          and x.estado = 'rechazada' order by x.id desc limit 1) as motivo_rechazo
                 from fallas f join propietarios p on p.id = f.propietario_id
                 join permisos_edificacion pe on pe.id = f.permiso_id
                 join subcontratistas s on s.id = f.subcontratista_id where f.id = %s""",
            (falla_id,),
        ).fetchone()
    accion, detalle = "Envió la orden de reparación por correo", datos["subcontratista"]
    try:
        foto = _foto(datos["foto"])
        enviar(*componer(datos, foto is not None), foto)
    except ServicioCaido as error:
        accion, detalle = "No se pudo enviar la orden por correo", str(error)
    with transaccion() as bd:
        anotar(bd, falla_id, SISTEMA, accion, detalle)
