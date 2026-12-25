"""Run the checks or serve the synthetic orders API. Requires Python 3.10+."""
import argparse
import json
import threading
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class OrderServer(ThreadingHTTPServer):
    def __init__(self, port, simulate_retry_defect=False):
        super().__init__(("127.0.0.1", port), Orders)
        self.orders = {}
        self.order_lock = threading.Lock()
        self.simulate_retry_defect = simulate_retry_defect


class Orders(BaseHTTPRequestHandler):

    def do_POST(self):
        if self.path != "/orders":
            return self.reply(404, {"error": "not_found"})
        key = self.headers.get("Idempotency-Key")
        payload = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        qty = payload.get("quantity")
        if not key or type(qty) is not int or not 1 <= qty <= 99:
            return self.reply(422, {"error": "invalid_order"})
        with self.server.order_lock:
            if key in self.server.orders:
                previous_qty, order = self.server.orders[key]
                if qty != previous_qty:
                    return self.reply(409, {"error": "key_reused"})
                status = 201 if self.server.simulate_retry_defect else 200
            else:
                order = {"id": len(self.server.orders) + 1, "quantity": qty}
                self.server.orders[key] = (qty, order)
                status = 201
        return self.reply(status, order)

    def reply(self, status, value):
        body = json.dumps(value).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *_):
        pass


CASES = [
    ("Create order", 2, "order-1", 201, {"id": 1, "quantity": 2}),
    ("Retry returns the existing order", 2, "order-1", 200, {"id": 1, "quantity": 2}),
    ("Same key with a changed quantity", 3, "order-1", 409, {"error": "key_reused"}),
    ("Quantity below minimum", 0, "order-2", 422, {"error": "invalid_order"}),
    ("Quantity above maximum", 100, "order-2", 422, {"error": "invalid_order"}),
    ("Quantity at maximum", 99, "order-2", 201, {"id": 2, "quantity": 99}),
    ("Missing idempotency key", 1, None, 422, {"error": "invalid_order"}),
]


def run_checks(simulate_retry_defect):
    results = []
    with OrderServer(0, simulate_retry_defect) as server:
        worker = threading.Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            for number, (name, qty, key, status, expected) in enumerate(CASES, 1):
                headers = {"Content-Type": "application/json"}
                if key:
                    headers["Idempotency-Key"] = key
                client = HTTPConnection("127.0.0.1", server.server_port, timeout=3)
                try:
                    client.request("POST", "/orders", json.dumps({"quantity": qty}), headers)
                    res = client.getresponse()
                    actual = json.loads(res.read())
                    passed = res.status == status and actual == expected
                    results.append(dict(id=f"API-{number:02}", case=name, passed=passed,
                                        expected_status=status, actual_status=res.status,
                                        expected_body=expected, actual_body=actual))
                finally:
                    client.close()
        finally:
            server.shutdown()
            worker.join()
    count = sum(r["passed"] for r in results)
    folder = Path(__file__).resolve().parent
    evidence = json.dumps(results, indent=2) + "\n"
    if simulate_retry_defect:
        (folder / "defect-evidence.json").write_text(evidence, encoding="utf-8")
        print(f"{count}/{len(results)} passed with the seeded retry defect.")
        return int(count != len(results))

    report = [
        "# AIVORA API regression sample",
        "",
        f"**Result: {count}/{len(results)} passed.**",
        "",
        "Scope: one order workflow against an original local demo API.",
        "Checks compare HTTP status and the complete JSON body.",
        "",
        "| ID | Scenario | Expected HTTP | Actual HTTP | Outcome |",
        "|---|---|---:|---:|---|",
    ]
    for r in results:
        outcome = "PASS" if r["passed"] else "FAIL"
        report.append(f'| {r["id"]} | {r["case"]} | {r["expected_status"]} | {r["actual_status"]} | {outcome} |')
    (folder / "REPORT.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    (folder / "evidence.json").write_text(evidence, encoding="utf-8")
    print(f"{count}/{len(results)} passed. Evidence written to REPORT.md and evidence.json.")
    return int(count != len(results))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true", help="Keep the demo API running for Postman.")
    parser.add_argument("--port", type=int, default=8766, help="Loopback port for --serve.")
    parser.add_argument("--simulate-retry-defect", action="store_true")
    args = parser.parse_args()
    if not args.serve:
        return run_checks(args.simulate_retry_defect)

    with OrderServer(args.port, args.simulate_retry_defect) as server:
        print(f"Demo API: http://127.0.0.1:{server.server_port}/orders", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

