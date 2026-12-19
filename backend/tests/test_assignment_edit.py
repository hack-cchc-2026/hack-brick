import unittest
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.orm import configure_mappers

import app.models
from app.models.observacion import Observacion
from app.services.assignment_edit import (
    AssignmentNotEditableError,
    apply_assignment_changes,
    assignment_snapshot,
    detect_changes,
    ensure_assignment_editable,
)


def _assigned_observation(estado: str = "asignada") -> Observacion:
    now = datetime.now(timezone.utc)
    return Observacion(
        recinto_id=uuid4(),
        etapa="postventa",
        estado=estado,
        categoria="Filtración sanitaria",
        severidad="alta",
        descripcion="Humedad en conexión sanitaria",
        responsable_id=uuid4(),
        plazo_limite=now + timedelta(hours=24),
        fecha_asignacion=now - timedelta(hours=1),
        recordatorio_enviado_at=now - timedelta(minutes=5),
        escalada_at=None,
        escalada_notificada_at=None,
    )


class AssignmentEditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        configure_mappers()

    def test_only_asignada_and_escalada_can_be_edited(self) -> None:
        ensure_assignment_editable("asignada")
        ensure_assignment_editable("escalada")
        for estado in ("borrador_ia", "pendiente_verificacion", "rechazada", "cerrada"):
            with self.subTest(estado=estado):
                with self.assertRaises(AssignmentNotEditableError):
                    ensure_assignment_editable(estado)

    def test_small_deadline_drift_is_not_a_change(self) -> None:
        observation = _assigned_observation()
        same_deadline = observation.plazo_limite + timedelta(seconds=30)

        changes = detect_changes(
            observation,
            categoria=observation.categoria,
            severidad=observation.severidad,
            responsable_id=observation.responsable_id,
            descripcion=observation.descripcion,
            nuevo_plazo=same_deadline,
        )

        self.assertEqual(changes, [])

    def test_detects_each_changed_field(self) -> None:
        observation = _assigned_observation()
        other_responsible = uuid4()

        changes = detect_changes(
            observation,
            categoria="Ajuste de cerrajería",
            severidad="media",
            responsable_id=other_responsible,
            descripcion="Descripción nueva",
            nuevo_plazo=observation.plazo_limite + timedelta(days=2),
        )

        self.assertEqual(
            changes,
            ["categoria", "severidad", "responsable_id", "descripcion", "plazo_limite"],
        )

    def test_reassignment_resets_reminder_and_restarts_assignment_date(self) -> None:
        observation = _assigned_observation()
        now = datetime.now(timezone.utc)
        new_responsible = uuid4()

        apply_assignment_changes(
            observation,
            categoria=observation.categoria,
            severidad=observation.severidad,
            responsable_id=new_responsible,
            descripcion=observation.descripcion,
            nuevo_plazo=now + timedelta(hours=24),
            now=now,
            cambios=["responsable_id"],
        )

        self.assertEqual(observation.responsable_id, new_responsible)
        self.assertEqual(observation.fecha_asignacion, now)
        self.assertIsNone(observation.recordatorio_enviado_at)

    def test_escalated_observation_keeps_its_escalation_record(self) -> None:
        escalated_at = datetime.now(timezone.utc) - timedelta(minutes=10)
        observation = _assigned_observation(estado="escalada")
        observation.escalada_at = escalated_at
        observation.escalada_notificada_at = escalated_at
        now = datetime.now(timezone.utc)

        apply_assignment_changes(
            observation,
            categoria=observation.categoria,
            severidad=observation.severidad,
            responsable_id=uuid4(),
            descripcion=observation.descripcion,
            nuevo_plazo=now + timedelta(hours=24),
            now=now,
            cambios=["responsable_id"],
        )

        self.assertEqual(observation.estado, "escalada")
        self.assertEqual(observation.escalada_at, escalated_at)
        self.assertEqual(observation.escalada_notificada_at, escalated_at)

    def test_snapshot_serializes_responsible_and_deadline(self) -> None:
        observation = _assigned_observation()

        snapshot = assignment_snapshot(observation)

        self.assertEqual(snapshot["responsable_id"], str(observation.responsable_id))
        self.assertEqual(snapshot["plazo_limite"], observation.plazo_limite.isoformat())
        self.assertEqual(snapshot["categoria"], observation.categoria)


if __name__ == "__main__":
    unittest.main()
