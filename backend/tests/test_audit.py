import unittest
from unittest.mock import MagicMock
from uuid import uuid4

from sqlalchemy.orm import configure_mappers

import app.models
from app.services.audit import (
    EventoNoPermitidoError,
    build_access_event,
    registrar_acceso,
)


class AccessAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        configure_mappers()

    def test_builds_known_event_with_client_data(self) -> None:
        user_id = uuid4()

        event = build_access_event(
            evento="login_ok",
            usuario_id=user_id,
            ip="10.0.0.5",
            user_agent="Mozilla/5.0",
            detalle=None,
        )

        self.assertEqual(event.evento, "login_ok")
        self.assertEqual(event.usuario_id, user_id)
        self.assertEqual(event.ip, "10.0.0.5")
        self.assertEqual(event.user_agent, "Mozilla/5.0")
        self.assertEqual(event.detalle, {})

    def test_rejects_unknown_event_names(self) -> None:
        with self.assertRaises(EventoNoPermitidoError):
            build_access_event(evento="borrar_todo", usuario_id=None, ip=None, user_agent=None)

    def test_never_stores_secrets_or_personal_data_in_detail(self) -> None:
        for forbidden in ("password", "Email", "token", "codigo_vinculacion"):
            with self.subTest(clave=forbidden):
                with self.assertRaises(EventoNoPermitidoError):
                    build_access_event(
                        evento="login_fallido",
                        usuario_id=None,
                        ip=None,
                        user_agent=None,
                        detalle={forbidden: "valor"},
                    )

    def test_truncates_long_user_agent(self) -> None:
        event = build_access_event(
            evento="acta_descargada",
            usuario_id=None,
            ip=None,
            user_agent="x" * 2000,
            detalle={"departamento_id": "40000000-0000-4000-8000-000000000001"},
        )

        self.assertEqual(len(event.user_agent), 512)

    def test_registrar_acceso_adds_event_to_session_without_committing(self) -> None:
        session = MagicMock()

        registrar_acceso(
            session,
            evento="evidencia_consultada",
            usuario_id=None,
            ip="127.0.0.1",
            user_agent=None,
            detalle={"observacion_id": "50000000-0000-4000-8000-000000000001"},
        )

        session.add.assert_called_once()
        session.commit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
