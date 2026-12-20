"""Orden de reparación por correo, sin red ni base de datos."""
import unittest
from datetime import date, datetime
from unittest import mock

import httpx

from app import config
from app.errores import ServicioCaido
from app.servicios import correo

DATOS = {
    "folio": "RNC-2026-1220-025", "codigo": "CER-05", "severidad": "alta", "plazo_solucion": date(2026, 12, 27),
    "recinto": "Baño", "descripcion": "<b>Se ve</b> oscuro", "reportada": datetime(2026, 12, 20, 9, 30),
    "analisis": {"codigo": "CER-05", "causa_probable": "Filtración bajo la pieza"}, "unidad": "Depto 401",
    "propietario": "Camila Rojas", "contacto": "unidad1@ejemplo.cl", "proyecto": "Edificio Demo Sur",
    "direccion": "Av. Los Aromos 1450", "comuna": "Ñuñoa", "subcontratista": "Revestimientos Maipo",
    "motivo_rechazo": None,
}


class PruebasCorreo(unittest.TestCase):
    def configurar(self, clave: str = "re_prueba", destino: str = "equipo@ejemplo.cl") -> None:
        for nombre, valor in (("RESEND_API_KEY", clave), ("CORREO_DESTINO", destino)):
            parche = mock.patch.object(config, nombre, valor)
            parche.start()
            self.addCleanup(parche.stop)

    def test_contenido_de_la_orden(self) -> None:
        asunto, html, texto = correo.componer(DATOS, con_foto=True)
        self.assertIn(DATOS["folio"], asunto)
        for esperado in ("Revestimientos Maipo", "27-12-2026", "Av. Los Aromos 1450", "Depto 401, Baño",
                         "unidad1@ejemplo.cl", "Alta (7 días)", "Filtración bajo la pieza"):
            self.assertIn(esperado, html)
            self.assertIn(esperado, texto)
        self.assertIn("cid:falla", html)
        self.assertNotIn("<b>Se ve", html)
        self.assertNotIn("Motivo del nuevo llamado", html)

    def test_omite_el_analisis_de_otra_falla(self) -> None:
        _, html, _ = correo.componer({**DATOS, "codigo": "CER-02", "motivo_rechazo": "Sigue suelta"}, con_foto=False)
        self.assertNotIn("Filtración", html)
        self.assertNotIn("Propuesta de la IA", html)
        self.assertNotIn("cid:falla", html)
        self.assertIn("Sigue suelta", html)

    def test_envio(self) -> None:
        self.configurar()
        with mock.patch.object(correo._cliente, "post", return_value=httpx.Response(200)) as post:
            correo.enviar("Asunto", "<p>Hola</p>", "Hola", b"foto")
        datos = post.call_args.kwargs["json"]
        self.assertEqual(datos["to"], ["equipo@ejemplo.cl"])
        self.assertEqual((datos["attachments"][0]["content_id"], datos["attachments"][0]["content"]), ("falla", "Zm90bw=="))

    def test_errores_claros(self) -> None:
        self.configurar()
        with mock.patch.object(correo._cliente, "post", return_value=httpx.Response(403)):
            with self.assertRaisesRegex(ServicioCaido, "correo de tu cuenta"):
                correo.enviar("A", "B", "C", None)
        with mock.patch.object(correo._cliente, "post", side_effect=httpx.ConnectTimeout("x")):
            with self.assertRaisesRegex(ServicioCaido, "No hubo respuesta"):
                correo.enviar("A", "B", "C", None)

    def test_sin_configurar_no_llama_a_la_red(self) -> None:
        self.configurar(clave="")
        with mock.patch.object(correo._cliente, "post") as post, self.assertRaises(ServicioCaido):
            correo.enviar("A", "B", "C", None)
        post.assert_not_called()


if __name__ == "__main__":
    unittest.main()
