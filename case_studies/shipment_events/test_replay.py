import json
import unittest
from pathlib import Path

from case_studies.shipment_events.replay import Event, Status, replay


def event(identifier, sequence, status, shipment="SHIP-A"):
    return Event(identifier, shipment, sequence, status)


class ShipmentReplayTests(unittest.TestCase):
    def test_ordered_delivery_reaches_delivered(self):
        events = [event("evt-1", 1, Status.CREATED), event("evt-2", 2, Status.IN_TRANSIT),
                  event("evt-3", 3, Status.DELIVERED)]
        self.assertEqual(replay(events), ({"SHIP-A": events[-1]}, ["applied"] * 3))

    def test_identical_event_is_applied_once(self):
        created = event("evt-1", 1, Status.CREATED)
        self.assertEqual(replay([created, created]), ({"SHIP-A": created}, ["applied", "duplicate"]))

    def test_delayed_delivery_fixture_keeps_newest_state(self):
        fixture = Path(__file__).with_name("delayed-event.json")
        rows = json.loads(fixture.read_text(encoding="utf-8"))
        events = [Event(row["event_id"], row["shipment_id"], row["sequence"], Status(row["status"]))
                  for row in rows]
        self.assertEqual(replay(events[:3]), ({"SHIP-A": events[1]}, ["applied", "applied", "stale"]))
        self.assertEqual(
            replay(events), ({"SHIP-A": events[1]}, ["applied", "applied", "stale", "duplicate"])
        )

    def test_reused_event_id_with_different_payload_is_a_conflict(self):
        original = event("evt-1", 1, Status.CREATED)
        changed = event("evt-1", 2, Status.IN_TRANSIT)
        self.assertEqual(
            replay([original, changed]), ({"SHIP-A": original}, ["applied", "event_id_conflict"])
        )

    def test_reused_sequence_cannot_overwrite_state(self):
        created = event("evt-1", 1, Status.CREATED)
        conflict = event("evt-2", 1, Status.IN_TRANSIT)
        self.assertEqual(
            replay([created, conflict]), ({"SHIP-A": created}, ["applied", "sequence_conflict"])
        )

    def test_newer_sequence_cannot_regress_status(self):
        delivered = event("evt-1", 3, Status.DELIVERED)
        regressed = event("evt-2", 4, Status.IN_TRANSIT)
        self.assertEqual(
            replay([delivered, regressed]), ({"SHIP-A": delivered}, ["applied", "status_regression"])
        )

    def test_older_sequence_on_another_shipment_is_independent(self):
        delivered = event("evt-1", 3, Status.DELIVERED)
        created = event("evt-2", 1, Status.CREATED, "SHIP-B")
        self.assertEqual(
            replay([delivered, created]), ({"SHIP-A": delivered, "SHIP-B": created}, ["applied", "applied"])
        )
