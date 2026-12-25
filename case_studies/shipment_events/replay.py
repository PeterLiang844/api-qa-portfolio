"""Apply synthetic shipment status snapshots and record the outcome of each delivery."""

from dataclasses import dataclass
from enum import Enum
from typing import Iterable


class Status(str, Enum):
    CREATED = "created"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"


STATUS_ORDER = {status: position for position, status in enumerate(Status)}


@dataclass(frozen=True)
class Event:
    event_id: str
    shipment_id: str
    sequence: int
    status: Status


def replay(events: Iterable[Event]) -> tuple[dict[str, Event], list[str]]:
    """Apply new snapshots in arrival order, keeping each shipment's newest valid state."""
    latest: dict[str, Event] = {}
    seen: dict[str, Event] = {}
    outcomes: list[str] = []
    for event in events:
        if event.event_id in seen:
            outcome = "duplicate" if seen[event.event_id] == event else "event_id_conflict"
        else:
            seen[event.event_id] = event
            current = latest.get(event.shipment_id)
            if current and event.sequence < current.sequence:
                outcome = "stale"
            elif current and event.sequence == current.sequence:
                outcome = "sequence_conflict"
            elif current and STATUS_ORDER[event.status] < STATUS_ORDER[current.status]:
                outcome = "status_regression"
            else:
                latest[event.shipment_id] = event
                outcome = "applied"
        outcomes.append(outcome)
    return latest, outcomes
