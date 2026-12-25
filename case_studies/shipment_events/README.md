# Shipment event replay QA

Tracking updates may arrive late or more than once. This demo replays synthetic
status snapshots in arrival order. Sequence numbers are authoritative per
shipment. Older snapshots, repeated deliveries and contradictory updates are
reported. The latest accepted shipment status remains available to the caller.

From the repository root, run:

```sh
python3 -m unittest -v case_studies.shipment_events.test_replay
```

**All 7 baseline tests passed.** The checks cover normal delivery,
duplicates, late events, conflicting IDs and sequences, and independent shipments.
[View the tests](test_replay.py).

## Defect report · SHIP-01

In the [synthetic event feed](delayed-event.json), a shipment is delivered
before an older in-transit update arrives.

| Arrival | Sequence | Incoming status | Expected outcome |
| --- | ---: | --- | --- |
| 1 | 1 | Created | Applied |
| 2 | 3 | Delivered | Applied |
| 3 | 2 | In transit | Stale |
| 4 | 3 | Delivered | Duplicate |

Replay the fixture with
`test_delayed_delivery_fixture_keeps_newest_state`. Inspect the state after
the third event to exercise the problem before the retry arrives.

Shipment `SHIP-A` should stay delivered at sequence 3.

An arrival-order overwrite shows **In
transit** as soon as event 3 arrives. The corrected replay reports that event
as **stale** and keeps **Delivered**. Event 4 is recorded as a duplicate.

Customers can see a delivered order move backward in tracking.
Apply snapshots based on shipment sequence and ignore exact repeat deliveries.
