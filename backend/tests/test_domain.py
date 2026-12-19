import asyncio
import unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.orm import configure_mappers

import app.models
from app.core.config import Settings
from app.api.endpoints._helpers import observation_detail
from app.models.observacion import Observacion
from app.models.recinto import Departamento, Recinto
from app.services.acta_generator import generate_acta_pdf
from app.services.ia_pipeline import classify_text
from app.services.sla_rules import (
    is_overdue,
    reminder_due_at,
    semaphore_for,
    suggested_deadline_seconds,
    warranty_for,
)
from app.services.state_machine import InvalidTransitionError, transition_observation


class ObservationWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        configure_mappers()

    def test_only_human_approval_closes_observation(self) -> None:
        observation = Observacion(
            recinto_id=uuid4(),
            etapa="postventa",
            estado="borrador_ia",
        )
        inspector_id = uuid4()

        transition_observation(
            observation,
            "asignada",
            user_id=inspector_id,
            action="asignacion_confirmada",
        )
        with self.assertRaises(InvalidTransitionError):
            transition_observation(
                observation,
                "cerrada",
                user_id=inspector_id,
                action="cierre",
            )

        transition_observation(
            observation,
            "pendiente_verificacion",
            user_id=None,
            action="evidencia_recibida",
        )
        transition_observation(
            observation,
            "cerrada",
            user_id=inspector_id,
            action="evidencia_aprobada",
        )
        self.assertEqual(observation.estado, "cerrada")
        self.assertEqual(len(observation.historial), 3)
        self.assertIsNotNone(observation.fecha_cierre)

    def test_rejected_evidence_can_be_resubmitted_but_not_closed_automatically(self) -> None:
        observation = Observacion(
            recinto_id=uuid4(),
            etapa="postventa",
            estado="pendiente_verificacion",
        )
        transition_observation(
            observation,
            "rechazada",
            user_id=uuid4(),
            action="evidencia_rechazada",
            detail={"comentario": "Falta corregir el borde"},
        )
        transition_observation(
            observation,
            "pendiente_verificacion",
            user_id=uuid4(),
            action="evidencia_reenviada",
        )
        self.assertEqual(observation.estado, "pendiente_verificacion")
        with self.assertRaises(InvalidTransitionError):
            transition_observation(
                observation,
                "cerrada",
                user_id=None,
                action="cierre_automatico",
            )

    def test_semaphore_marks_only_escalations_or_overdue_high_severity_red(self) -> None:
        now = datetime.now(timezone.utc)
        overdue_high = Observacion(
            estado="asignada",
            severidad="alta",
            plazo_limite=now - timedelta(seconds=1),
        )
        overdue_medium = Observacion(
            estado="asignada",
            severidad="media",
            plazo_limite=now - timedelta(seconds=1),
        )
        self.assertTrue(is_overdue(overdue_high, now))
        self.assertEqual(semaphore_for([overdue_high], now=now), "rojo")
        self.assertEqual(semaphore_for([overdue_medium], now=now), "amarillo")
        self.assertEqual(semaphore_for([]), "verde")

    def test_classification_and_lguc_warranty_for_postventa_defects(self) -> None:
        category, specialty, severity, _ = classify_text(
            "Filtración de cañería bajo lavamanos"
        )
        self.assertEqual((category, specialty, severity), (
            "Filtración sanitaria",
            "sanitaria_canerias",
            "alta",
        ))
        self.assertEqual(warranty_for(specialty), "instalaciones_5a")
        self.assertEqual(warranty_for("estructura"), "estructura_10a")

    def test_sla_demo_and_production_profiles_are_independent_of_mock_ai(self) -> None:
        settings = Settings(
            database_url="postgresql+asyncpg://user:pass@localhost/brickia",
            jwt_secret_key="a-secret-key-with-at-least-32-characters",
            demo_mode=False,
            use_mock_ai=False,
        )
        self.assertEqual(
            suggested_deadline_seconds(
                "sanitaria_canerias",
                "alta",
                settings=settings,
            ),
            24 * 60 * 60,
        )
        assigned_at = datetime(2026, 1, 1, tzinfo=timezone.utc)
        deadline = assigned_at + timedelta(hours=24)
        self.assertEqual(
            reminder_due_at(
                assigned_at=assigned_at,
                deadline=deadline,
                severity="alta",
                settings=settings,
            ),
            assigned_at + timedelta(hours=12),
        )

    def test_detail_builder_passes_storage_paths_as_keyword_arguments(self) -> None:
        observation = Observacion(
            id=uuid4(),
            recinto=Recinto(
                nombre="Living",
                departamento=Departamento(nombre="Depto 401"),
            ),
            etapa="postventa",
            estado="borrador_ia",
            foto_antes_path="evidence/before.jpg",
            foto_despues_path="evidence/after.jpg",
            historial=[],
        )
        calls = []

        async def signed_url(*, path: str) -> str:
            calls.append(path)
            return f"https://storage.example/{path}"

        detail = asyncio.run(observation_detail(observation, signed_url_factory=signed_url))
        self.assertEqual(calls, ["evidence/before.jpg", "evidence/after.jpg"])
        self.assertEqual(detail["departamento"], "Depto 401")
        self.assertTrue(detail["foto_despues_url"].endswith("after.jpg"))

    def test_acta_is_pdf_and_evidence_links_are_clickable(self) -> None:
        room = Recinto(
            nombre="Living",
            plano_x=0.0,
            plano_y=0.0,
            plano_w=0.5,
            plano_h=0.5,
        )
        observation = Observacion(
            id=uuid4(),
            estado="cerrada",
            categoria="Reparación <validada>",
            especialidad="pintura",
            descripcion="Muro corregido",
            recinto=room,
        )
        pdf = generate_acta_pdf(
            edificio="Edificio Demo Sur",
            departamento="Depto 401",
            observaciones=[observation],
            evidence_urls={
                observation.id: (
                    "https://storage.example/antes?token=a&b=c",
                    "https://storage.example/despues?token=x",
                )
            },
        )
        self.assertTrue(pdf.startswith(b"%PDF-"))
        self.assertIn(b"/URI", pdf)


if __name__ == "__main__":
    unittest.main()
