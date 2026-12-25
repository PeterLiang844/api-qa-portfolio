# AIVORA API regression sample

**Result: 7/7 passed.**

Scope: one order workflow against an original local demo API.
Checks compare HTTP status and the complete JSON body.

| ID | Scenario | Expected HTTP | Actual HTTP | Outcome |
|---|---|---:|---:|---|
| API-01 | Create order | 201 | 201 | PASS |
| API-02 | Retry returns the existing order | 200 | 200 | PASS |
| API-03 | Same key with a changed quantity | 409 | 409 | PASS |
| API-04 | Quantity below minimum | 422 | 422 | PASS |
| API-05 | Quantity above maximum | 422 | 422 | PASS |
| API-06 | Quantity at maximum | 201 | 201 | PASS |
| API-07 | Missing idempotency key | 422 | 422 | PASS |
