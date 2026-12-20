"""Reglas de negocio puras: sin base de datos ni red."""
import time
import unittest
from datetime import date
from io import BytesIO
from unittest import mock

from PIL import Image

from app import config, imagenes
from app.dominio import reglas
from app.dominio.catalogo import CATALOGO
from app.dominio.seleccion import Candidato, evaluar, recomendar
from app.errores import ErrorNegocio, EstadoInvalido
from app.servicios import ia


def candidato(id: int, **cambios: int) -> Candidato:
    base = {"capacidad": 5, "casos_activos": 0, "trabajos_terminados": 10, "trabajos_a_tiempo": 10, "rechazos": 0}
    return Candidato(id=id, nombre=f"Sub {id}", **{**base, **cambios})


def foto(formato: str, tamano: tuple[int, int] = (40, 30)) -> bytes:
    salida = BytesIO()
    Image.new("RGB", tamano, "white").save(salida, formato)
    return salida.getvalue()


class PruebasReglas(unittest.TestCase):
    def test_umbrales_de_alerta(self) -> None:
        esperado = {0: [], 3: [], 4: [4], 5: [4], 6: [4, 6], 9: [4, 6]}
        for propietarios, umbrales in esperado.items():
            self.assertEqual(reglas.umbrales_alcanzados(propietarios), umbrales)

    def test_revision_manual_al_tercer_rechazo(self) -> None:
        self.assertFalse(reglas.requiere_revision(2))
        self.assertTrue(reglas.requiere_revision(3))

    def test_motivo_obligatorio(self) -> None:
        for vacio in (None, "", "   "):
            with self.assertRaises(ErrorNegocio):
                reglas.exigir_motivo(vacio)
        self.assertEqual(reglas.exigir_motivo(" borrosa "), "borrosa")

    def test_estado_invalido(self) -> None:
        with self.assertRaises(EstadoInvalido):
            reglas.exigir_estado(reglas.CERRADO, reglas.DETECTADO)

    def test_plazos(self) -> None:
        hoy = date(2026, 12, 19)
        self.assertEqual(reglas.plazo_sugerido("critica", hoy), date(2026, 12, 20))
        self.assertEqual(reglas.plazo_sugerido("alta", hoy), date(2026, 12, 26))
        self.assertEqual(reglas.validar_plazo(hoy, hoy), hoy)
        with self.assertRaises(ErrorNegocio):
            reglas.validar_plazo(date(2026, 12, 18), hoy)

    def test_garantia_desde_cbr(self) -> None:
        self.assertEqual(reglas.vencimiento_garantia(date(2026, 5, 10)), date(2029, 5, 10))
        self.assertEqual(reglas.vencimiento_garantia(date(2024, 2, 29)), date(2027, 2, 28))

    def test_catalogo_completo(self) -> None:
        self.assertEqual(len(CATALOGO), 16)
        self.assertEqual({t.categoria for t in CATALOGO.values()}, {"ceramicas", "puertas"})


class PruebasSeleccion(unittest.TestCase):
    def test_prefiere_mejor_cumplimiento(self) -> None:
        mejor = recomendar([candidato(1, trabajos_a_tiempo=5), candidato(2)], set())
        self.assertEqual(mejor.candidato.id, 2)

    def test_penaliza_rechazos_y_carga(self) -> None:
        limpio = evaluar(candidato(1)).puntaje
        self.assertEqual(limpio, 100)
        self.assertLess(evaluar(candidato(1, rechazos=3)).puntaje, limpio)
        self.assertLess(evaluar(candidato(1, casos_activos=5)).puntaje, limpio)

    def test_siguiente_y_sin_alternativa(self) -> None:
        candidatos = [candidato(1), candidato(2, rechazos=1)]
        self.assertEqual(recomendar(candidatos, {1}).candidato.id, 2)
        self.assertIsNone(recomendar(candidatos, {1, 2}))

    def test_sin_historial_no_divide_por_cero(self) -> None:
        nuevo = evaluar(candidato(1, trabajos_terminados=0, trabajos_a_tiempo=0))
        self.assertEqual(nuevo.puntaje, 60)
        self.assertIn("Aún no tiene", nuevo.justificacion)

    def test_sobrecarga_no_da_puntaje_negativo(self) -> None:
        self.assertGreaterEqual(evaluar(candidato(1, casos_activos=50, rechazos=90, trabajos_a_tiempo=0)).puntaje, 0)


class PruebasImagenes(unittest.TestCase):
    def test_convierte_a_jpeg(self) -> None:
        for formato in ("JPEG", "PNG", "WEBP", "HEIF"):
            with self.subTest(formato):
                resultado = Image.open(BytesIO(imagenes.normalizar(foto(formato))))
                self.assertEqual(resultado.format, "JPEG")

    def test_reduce_fotos_grandes(self) -> None:
        resultado = Image.open(BytesIO(imagenes.normalizar(foto("JPEG", (4000, 3000)))))
        self.assertEqual(resultado.size, (1600, 1200))

    def test_respeta_la_orientacion_del_celular(self) -> None:
        exif = Image.Exif()
        exif[0x0112] = 6  # Girada 90 grados
        salida = BytesIO()
        Image.new("RGB", (4000, 3000), "white").save(salida, "JPEG", exif=exif)
        resultado = Image.open(BytesIO(imagenes.normalizar(salida.getvalue())))
        self.assertEqual(resultado.size, (1200, 1600))
        self.assertFalse(resultado.getexif())

    def test_rechaza_archivos_invalidos(self) -> None:
        for contenido in (b"", b"esto no es una foto", foto("PNG")[:40], b"0" * (imagenes.TAMANO_MAXIMO + 1)):
            with self.assertRaises(ErrorNegocio):
                imagenes.normalizar(contenido)


class PruebasAgente(unittest.TestCase):
    def test_sin_clave_no_inventa_resultado(self) -> None:
        with mock.patch("app.config.GEMINI_API_KEY", ""):
            self.assertIsNone(ia.analizar(b"foto", "Baño", ""))

    def test_fallo_del_proveedor_no_detiene_el_caso(self) -> None:
        with (
            mock.patch("app.config.GEMINI_API_KEY", "clave"),
            mock.patch("app.servicios.ia.genai.Client", side_effect=RuntimeError("caído")),
            self.assertLogs("app.servicios.ia", "WARNING"),
        ):
            self.assertIsNone(ia.analizar(b"foto", "Baño", ""))

    def test_respuesta_fuera_del_catalogo_se_descarta(self) -> None:
        cliente = mock.MagicMock()
        cliente.__enter__.return_value.interactions.create.return_value.output_text = '{"codigo": "XXX-99"}'
        with (
            mock.patch("app.config.GEMINI_API_KEY", "clave"),
            mock.patch("app.servicios.ia.genai.Client", return_value=cliente),
            self.assertLogs("app.servicios.ia", "WARNING"),
        ):
            self.assertIsNone(ia.analizar(b"foto", "Baño", ""))

    def _comparar_con(self, pedir) -> ia.Comparacion | None:  # noqa: ANN001
        with (
            mock.patch("app.config.GEMINI_API_KEY", "clave"),
            mock.patch.object(ia, "ESPERA_PRINCIPAL", 0.2),
            mock.patch.object(ia, "_pedir", side_effect=pedir),
        ):
            return ia.comparar(b"antes", b"despues", "grieta")

    def test_prefiere_el_modelo_principal(self) -> None:
        def pedir(nombre: str, *_: object) -> ia.Comparacion:
            if nombre == config.GEMINI_MODELO:
                time.sleep(0.05)
            return ia.Comparacion(resultado="resuelto", explicacion=nombre)

        self.assertEqual(self._comparar_con(pedir).explicacion, config.GEMINI_MODELO)

    def test_usa_el_respaldo_si_el_principal_tarda_o_falla(self) -> None:
        for demora in (1.0, 0.0):
            with self.subTest(demora=demora):

                def pedir(nombre: str, *_: object) -> ia.Comparacion | None:
                    if nombre == config.GEMINI_MODELO:
                        time.sleep(demora)
                        return None
                    return ia.Comparacion(resultado="resuelto", explicacion=nombre)

                inicio = time.monotonic()
                self.assertEqual(self._comparar_con(pedir).explicacion, config.GEMINI_RESPALDO)
                self.assertLess(time.monotonic() - inicio, 0.6)

    def test_sin_respuesta_de_ninguno(self) -> None:
        self.assertIsNone(self._comparar_con(lambda *_: None))


class PruebasPublicacion(unittest.TestCase):
    def test_publicada_exige_clave(self) -> None:
        for en_render, clave, falla in ((True, "", True), (True, "corta", True), (True, "ladrillo", False), (False, "", False)):
            with (
                self.subTest(en_render=en_render, clave=clave),
                mock.patch("app.config.EN_RENDER", en_render),
                mock.patch("app.config.CLAVE_ACCESO", clave),
            ):
                if falla:
                    self.assertRaises(RuntimeError, config.exigir_clave_si_es_publica)
                else:
                    config.exigir_clave_si_es_publica()


class PruebasAcceso(unittest.TestCase):
    def setUp(self) -> None:
        from fastapi.testclient import TestClient

        from app.main import app

        self.api = TestClient(app)  # Sin contexto: no abre la base de datos.

    def test_abierta_si_no_hay_clave(self) -> None:
        with mock.patch("app.config.CLAVE_ACCESO", ""):
            self.assertEqual(self.api.get("/api/salud").status_code, 200)

    def test_exige_la_clave_en_toda_la_api(self) -> None:
        with mock.patch("app.config.CLAVE_ACCESO", "ladrillo"):
            for ruta in ("/api/salud", "/api/fallas", "/api/fotos/1", "/api/docs", "/api/openapi.json"):
                self.assertEqual(self.api.get(ruta).status_code, 401, ruta)
            self.assertEqual(self.api.post("/api/acceso", json={"clave": "otra"}).status_code, 401)
            self.api.cookies.set("brickia_acceso", "falsa")
            self.assertEqual(self.api.get("/api/salud").status_code, 401)
            self.api.cookies.clear()
            self.assertEqual(self.api.post("/api/acceso", json={"clave": "ladrillo"}).status_code, 204)
            self.assertEqual(self.api.get("/api/salud").status_code, 200)
        with mock.patch("app.config.CLAVE_ACCESO", "nueva"):
            self.assertEqual(self.api.get("/api/salud").status_code, 401)


if __name__ == "__main__":
    unittest.main()
