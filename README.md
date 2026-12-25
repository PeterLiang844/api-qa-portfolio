# AIVORA | QA automation portfolio

I build runnable checks and evidence that developers can use to reproduce
delivery problems. These three independent demos use synthetic data.

| Case study | What was tested | Baseline result | Evidence |
| --- | --- | --- | --- |
| Order API regression | Order creation, retries and invalid inputs | 7/7 | [Report](REPORT.md) · [Bug report](BUG-REPORT.md) · [Postman collection](AIVORA-API-QA.postman_collection.json) |
| Inventory CSV import | SKU and warehouse matching, quantity limits, duplicate-row rejection | 7/7 | [Case study and defect report](case_studies/catalog_import/README.md) |
| Shipment event replay | Duplicate deliveries, late updates and status conflicts | 7/7 | [Case study and defect report](case_studies/shipment_events/README.md) |

Run all three from the repository root with Python 3.10+. On Windows, use
`py -3` if your Python installation uses the Python launcher.

```sh
python3 run_demo.py
python3 -m unittest -v case_studies.catalog_import.test_catalog case_studies.shipment_events.test_replay
```

## Order API with Postman

This portfolio sample shows how an order API is tested and how results are handed
off to a development team. It uses a synthetic API and runs entirely on your
computer. All orders and results come from the demo.

- [Test report](REPORT.md) shows seven baseline cases with expected and observed status codes.
- [Example bug report](BUG-REPORT.md) documents a deliberately introduced retry regression.
- [Postman collection](AIVORA-API-QA.postman_collection.json) contains seven requests and 14 assertions.
- [Baseline evidence](evidence.json) and [defect evidence](defect-evidence.json) show the actual JSON responses.

### Python runner

`python3 run_demo.py` starts a temporary loopback API, verifies HTTP status codes and JSON
responses, and regenerates `REPORT.md` and `evidence.json`. It exits nonzero if a
check fails.

### Run in Postman

1. In a terminal, run `python3 run_demo.py --serve` and leave it open.
2. Import `AIVORA-API-QA.postman_collection.json` into the Postman desktop app.
3. Run the full collection in order. The default URL is
   `http://127.0.0.1:8766`. Each full run uses a fresh set of order keys.
4. Expect seven requests and 14 passing assertions. Press Ctrl+C in the terminal
   when finished.

The API binds to loopback. For Newman, run the API and collection runner in the
same environment. With Newman available on your PATH, run
`newman run AIVORA-API-QA.postman_collection.json`.

### Reproduce the example defect

Run `python3 run_demo.py --simulate-retry-defect`. Expect six passes and a
nonzero exit status. The run saves its results to `defect-evidence.json`.
To see the same failure in Postman, stop the baseline server, then run
`python3 run_demo.py --serve --simulate-retry-defect` and rerun the collection.

If you change the test cases, regenerate the collection with
`python3 build_collection.py`.
