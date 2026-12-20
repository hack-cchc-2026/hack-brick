"""Flujo completo por la API, contra PostgreSQL real en un esquema aparte que se borra al terminar.

Storage y Gemini se reemplazan por dobles. Se omite si no hay DATABASE_URL.
"""
import time
import unittest
from datetime import date, timedelta
from io import BytesIO
from unittest import mock

import psycopg
from fastapi.testclient import TestClient
from PIL import Image

from app import almacenamiento, config
from app.errores import ServicioCaido
from app.servicios import agente, correo, ia

ESQUEMA = "brickia_pruebas"
ANALISIS = ia.Analisis(
    codigo="CER-05", evidencia_suficiente=True, observacion_foto="", descripcion="Mancha oscura en la junta.",
    elemento="Junta de piso", severidad="alta", confianza="alta", causa_probable="Filtración bajo la pieza",
    contencion="No usar la ducha", accion_correctiva="Retirar, impermeabilizar y reponer.",
    verificacion_terreno="Medir humedad con higrómetro",
)


def foto() -> dict:
    salida = BytesIO()
    Image.new("RGB", (60, 40), "gray").save(salida, "JPEG")
    return {"foto": ("foto.jpg", salida.getvalue(), "image/jpeg")}


@unittest.skipUnless(config.URL_BD, "Falta DATABASE_URL")
class PruebasFlujo(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        from app.main import app
        from app.preparar_bd import preparar

        cls.archivos: dict[str, bytes] = {}
        cls.correos: list[tuple] = []
        for parche in (
            mock.patch.object(config, "ESQUEMA_BD", ESQUEMA),
            mock.patch.object(config, "CLAVE_ACCESO", ""),
            mock.patch.object(almacenamiento, "guardar", lambda ruta, contenido, tipo: cls.archivos.update({ruta: contenido})),
            mock.patch.object(almacenamiento, "leer", lambda ruta: cls.archivos[ruta]),
            mock.patch.object(correo, "enviar", lambda *datos: cls.correos.append(datos)),
            mock.patch.object(ia, "comparar", lambda *_: ia.Comparacion(resultado="resuelto", explicacion="Sin mancha.")),
        ):
            parche.start()
            cls.addClassCleanup(parche.stop)
        preparar(ESQUEMA, reiniciar=True)
        cls.addClassCleanup(cls._borrar_esquema)
        cls.api = TestClient(app)
        cls.api.__enter__()
        cls.addClassCleanup(cls.api.__exit__, None, None, None)
        cls.propietarios = cls.api.get("/api/propietarios").json()

    @staticmethod
    def _borrar_esquema() -> None:
        with psycopg.connect(config.URL_BD, prepare_threshold=None) as bd:
            bd.execute(f"drop schema if exists {ESQUEMA} cascade")

    def setUp(self) -> None:
        parche = mock.patch.object(ia, "analizar", return_value=ANALISIS)
        self._analizar = parche.start()
        self.addCleanup(parche.stop)

    def ok(self, respuesta, codigo: int = 200):  # noqa: ANN001, ANN201
        self.assertEqual(respuesta.status_code, codigo, respuesta.text)
        return respuesta.json()

    def esperar(self, falla_id: int, tipo: str, cantidad: int = 1) -> dict:
        limite = time.monotonic() + 15
        while time.monotonic() < limite:
            avisos = [
                n for n in self.ok(self.api.get("/api/notificaciones")) if n["falla_id"] == falla_id and n["tipo"] == tipo
            ]
            if len(avisos) >= cantidad:
                return avisos[0]
            time.sleep(0.2)
        self.fail(f"No llegó la notificación «{tipo}»")

    def esperar_alertas(self, permiso: str) -> list[int]:
        """Las alertas se calculan justo después del aviso."""
        limite = time.monotonic() + 10
        umbrales: list[int] = []
        while not umbrales and time.monotonic() < limite:
            alertas = self.ok(self.api.get("/api/alertas?limite=100"))["alertas"]
            umbrales = [a["umbral"] for a in alertas if a["permiso"] == permiso]
        return umbrales

    def esperar_historial(self, falla_id: int, accion: str) -> str:
        limite = time.monotonic() + 15
        while time.monotonic() < limite:
            for paso in self.ok(self.api.get(f"/api/fallas/{falla_id}"))["historial"]:
                if paso["accion"] == accion:
                    return paso["detalle"]
            time.sleep(0.2)
        self.fail(f"No quedó en el historial «{accion}»")

    def reportar(self, indice: int) -> int:
        propietario = self.propietarios[indice]["id"]
        datos = {"recinto": "Baño", "descripcion": "Se ve oscuro"}
        ruta = f"/api/propietarios/{propietario}/fallas"
        falla_id = self.ok(self.api.post(ruta, data=datos, files=foto()), 201)["id"]
        self.esperar(falla_id, "solicitud")
        return falla_id

    def accion(self, falla_id: int, ruta: str, esperado: int = 200, **datos: object) -> dict:
        return self.ok(self.api.post(f"/api/fallas/{falla_id}/{ruta}", json=datos), esperado)

    def asignar(self, falla_id: int) -> dict:
        return self.accion(falla_id, "propuesta/aprobar", plazo=str(date.today() + timedelta(days=5)))

    def enviar_despues(self, falla_id: int, cantidad: int) -> None:
        self.ok(self.api.post(f"/api/fallas/{falla_id}/fotos", data={"comentario": "Listo"}, files=foto()), 201)
        self.esperar(falla_id, "despues", cantidad)

    def test_1_del_reporte_a_la_ficha(self) -> None:
        permiso = self.propietarios[0]["permiso"]
        antes = {a["umbral"] for a in self.ok(self.api.get("/api/alertas?limite=100"))["alertas"] if a["permiso"] == permiso}
        self.assertEqual(antes, set())
        falla_id = self.reportar(0)

        falla = self.ok(self.api.get(f"/api/fallas/{falla_id}"))
        self.assertEqual((falla["estado"], falla["codigo"], falla["riesgo"]), ("Detectado", "CER-05", "alto"))
        self.assertIsNone(falla["propuesta"])
        self.assertEqual(self.esperar_alertas(permiso), [4])

        self.accion(falla_id, "decision-foto", 422, aprobada=False, motivo="  ")
        self.accion(falla_id, "ficha", 409)
        falla = self.accion(falla_id, "decision-foto", aprobada=True)
        self.assertEqual(falla["estado"], "En diagnóstico")
        self.assertEqual(falla["propuesta"]["estado"], "pendiente")
        self.assertIsNone(falla["subcontratista"])
        self.accion(falla_id, "decision-foto", 409, aprobada=True)

        primero = falla["propuesta"]["nombre"]
        self.accion(falla_id, "propuesta/siguiente", 409)
        falla = self.accion(falla_id, "propuesta/rechazar", motivo="Sin cupo esta semana")
        self.assertTrue(falla["hay_alternativa"])
        falla = self.accion(falla_id, "propuesta/siguiente")
        self.assertNotEqual(falla["propuesta"]["nombre"], primero)
        self.accion(falla_id, "propuesta/aprobar", 422, plazo="2020-01-01")
        falla = self.asignar(falla_id)
        self.assertEqual((falla["estado"], falla["subcontratista"]), ("En reparación", falla["propuesta"]["nombre"]))
        self.esperar_historial(falla_id, "Envió la orden de reparación por correo")
        asunto, html, texto, adjunta = next(c for c in self.correos if falla["folio"] in c[0])
        self.assertIn("CER-05", texto)
        self.assertIn(falla["subcontratista"], html)
        self.assertTrue(adjunta)

        self.enviar_despues(falla_id, 1)
        self.assertEqual(self.api.post(f"/api/fallas/{falla_id}/fotos", files=foto()).status_code, 409)
        falla = self.accion(falla_id, "decision-foto", aprobada=True)
        self.assertEqual(falla["estado"], "Cerrado conforme")
        self.assertIsNotNone(falla["fecha_solucion"])
        falla = self.accion(falla_id, "ficha", 201)
        pdf = self.api.get(f"/api/fichas/{falla['fichas'][0]['id']}")
        self.assertTrue(pdf.content.startswith(b"%PDF"))
        self.assertGreaterEqual(len(falla["historial"]), 9)

        # La alerta queda en el historial aunque el conteo baje.
        alertas = [a for a in self.ok(self.api.get("/api/alertas?limite=100"))["alertas"] if a["permiso"] == permiso]
        self.assertEqual([a["umbral"] for a in alertas], [4])

    def test_2_tres_rechazos_de_servicio(self) -> None:
        falla_id = self.reportar(1)
        self.accion(falla_id, "decision-foto", aprobada=True)
        for intento in range(1, 4):
            self.asignar(falla_id)
            self.enviar_despues(falla_id, intento)
            falla = self.accion(falla_id, "decision-foto", aprobada=False, motivo="Sigue húmedo")
            self.assertEqual((falla["estado"], falla["rechazos_servicio"]), ("En diagnóstico", intento))
            self.assertEqual(falla["requiere_revision_manual"], intento == 3)
            self.assertEqual(falla["propuesta"]["estado"], "rechazada")
            if intento < 3:
                self.assertTrue(falla["hay_alternativa"])
                self.accion(falla_id, "propuesta/siguiente")
        # Ya se propuso a los tres de la especialidad: solo queda volver a llamar al último.
        self.assertFalse(falla["hay_alternativa"])
        self.accion(falla_id, "propuesta/siguiente", 409)

        lista = self.ok(self.api.get("/api/fallas"))
        etiquetadas = [f["requiere_revision_manual"] for f in lista]
        self.assertEqual(etiquetadas, sorted(etiquetadas, reverse=True))
        rechazos = [f["rechazos_servicio"] for f in self.ok(self.api.get("/api/fallas?orden=rechazos"))]
        self.assertEqual(rechazos, sorted(rechazos, reverse=True))

        self.asignar(falla_id)
        self.enviar_despues(falla_id, 4)
        falla = self.accion(falla_id, "decision-foto", aprobada=True)
        self.assertFalse(falla["requiere_revision_manual"])

    def test_3_sin_analisis_se_clasifica_a_mano(self) -> None:
        self._analizar.return_value = None
        falla_id = self.reportar(2)
        self.assertEqual(self.ok(self.api.get(f"/api/fallas/{falla_id}"))["analisis_estado"], "no_disponible")
        self.accion(falla_id, "decision-foto", 422, aprobada=True)
        falla = self.accion(falla_id, "decision-foto", aprobada=True, codigo="PUE-03")
        self.assertEqual((falla["categoria"], falla["severidad"]), ("puertas", "media"))

    def test_4_rechazo_de_la_foto_inicial(self) -> None:
        falla_id = self.reportar(3)
        propietario = self.propietarios[3]["id"]
        falla = self.accion(falla_id, "decision-foto", aprobada=False, motivo="Está borrosa")
        self.assertEqual((falla["estado"], falla["rechazos_servicio"]), ("Requiere más evidencia", 0))
        avisos = self.ok(self.api.get(f"/api/notificaciones?propietario={propietario}"))
        self.assertEqual(avisos[0]["mensaje"], "Está borrosa")
        self.ok(self.api.post(f"/api/fallas/{falla_id}/fotos", files=foto()), 201)
        self.esperar(falla_id, "solicitud", 2)
        self.assertEqual(self.ok(self.api.get(f"/api/fallas/{falla_id}"))["estado"], "Detectado")

    def test_5_afectados_y_contadores(self) -> None:
        falla_id = self.reportar(0)
        mismos = [p["id"] for p in self.propietarios[:8]]
        ajeno = self.propietarios[8]["id"]
        ruta = f"/api/fallas/{falla_id}/afectados"
        self.ok(self.api.put(ruta, json={"propietarios": [ajeno]}), 422)
        falla = self.ok(self.api.put(ruta, json={"propietarios": mismos}))
        self.assertEqual(falla["afectados"], 8)
        permiso = self.ok(self.api.get("/api/permisos"))[0]
        self.assertEqual((permiso["propietarios_afectados"], permiso["mayor_falla"]["id"]), (8, falla_id))
        umbrales = {
            a["umbral"]
            for a in self.ok(self.api.get("/api/alertas?limite=100"))["alertas"]
            if a["permiso"] == permiso["numero"]
        }
        self.assertEqual(umbrales, {4, 6})

    def test_6_el_aviso_llega_aunque_el_modelo_tarde(self) -> None:
        self._analizar.side_effect = lambda *_: time.sleep(3) or ANALISIS
        with mock.patch.object(agente, "ESPERA_ANTES_DE_AVISAR", 0.5):
            falla_id = self.reportar(4)
            self.assertEqual(self.ok(self.api.get(f"/api/fallas/{falla_id}"))["analisis_estado"], "en_curso")
            limite = time.monotonic() + 10
            while self.ok(self.api.get(f"/api/fallas/{falla_id}"))["analisis_estado"] == "en_curso":
                self.assertLess(time.monotonic(), limite)
                time.sleep(0.2)

    def test_7_errores_de_entrada(self) -> None:
        ruta = f"/api/propietarios/{self.propietarios[0]['id']}/fallas"
        texto = {"foto": ("x.jpg", b"no soy una foto", "image/jpeg")}
        self.ok(self.api.post(ruta, data={"recinto": "Baño"}, files=texto), 422)
        self.ok(self.api.post(ruta, data={"recinto": "Azotea"}, files=foto()), 422)
        self.ok(self.api.get("/api/fallas/999999"), 404)

    def test_8_alertas_por_riesgo_y_de_a_diez(self) -> None:
        pagina = self.ok(self.api.get("/api/alertas"))
        self.assertEqual(len(pagina["alertas"]), 10)
        self.assertGreater(pagina["total"], 10)
        orden = [{"alto": 0, "medio": 1, "bajo": 2}[a["riesgo"]] for a in pagina["alertas"]]
        self.assertEqual(orden, sorted(orden))

    def test_9_si_el_correo_falla_la_asignacion_queda(self) -> None:
        falla_id = self.reportar(5)
        self.accion(falla_id, "decision-foto", aprobada=True)
        with mock.patch.object(correo, "enviar", side_effect=ServicioCaido("Sin servicio.")):
            self.assertEqual(self.asignar(falla_id)["estado"], "En reparación")
            detalle = self.esperar_historial(falla_id, "No se pudo enviar la orden por correo")
        self.assertEqual(detalle, "Sin servicio.")


if __name__ == "__main__":
    unittest.main()
