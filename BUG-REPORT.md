# API-02 | Retried order returns 201 instead of 200

**Environment:** Local synthetic orders API with the seeded retry regression enabled.

**Impact:** A consumer that treats HTTP 201 as a new order may incorrectly
classify a retry. Both responses contain the same order ID in this demo.

## Reproduction

1. Start a fresh demo server with `python3 run_demo.py --serve --simulate-retry-defect`.
2. Send `POST /orders` with `Idempotency-Key: demo-1` and JSON body `{"quantity": 2}`.
3. Send the same request again using the same key and payload.

| Request | Expected | Observed |
|---|---|---|
| Initial request | HTTP 201, order `{"id": 1, "quantity": 2}` | HTTP 201, same body |
| Retry | HTTP 200, same order ID and quantity | HTTP 201, same order ID and quantity |

**Suggested fix:** Return HTTP 200 for an identical retry. Keep HTTP 201 for a new
order and HTTP 409 when the same key is reused with a different quantity.

**Retest:** The baseline run passed all seven cases. The seeded run failed
API-02 only. See [captured defect evidence](defect-evidence.json).
