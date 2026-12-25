"""Regenerate the Postman collection from the same cases as the Python runner."""
import json
from pathlib import Path

from run_demo import CASES


def build_request(number, case):
    name, quantity, key, status, expected = case
    headers = [{"key": "Content-Type", "value": "application/json"}]
    if key:
        headers.append({"key": "Idempotency-Key", "value": "{{run_id}}-" + key})
    events = []
    if number == 1:
        events.append({
            "listen": "prerequest",
            "script": {"exec": [
                'pm.collectionVariables.set("run_id", pm.variables.replaceIn("{{$guid}}"));',
            ]},
        })

    script = [
        f'pm.test("HTTP {status}", function () {{ pm.response.to.have.status({status}); }});',
        'pm.test("Response matches the order contract", function () {',
        "    const body = pm.response.json();",
    ]
    if "id" in expected:
        script.append('    pm.expect(Number.isInteger(body.id) && body.id > 0).to.equal(true);')
        if number == 2:
            script.append('    pm.expect(body.id).to.equal(pm.collectionVariables.get("first_order_id"));')
        elif number == 6:
            script.append('    pm.expect(body.id).to.not.equal(pm.collectionVariables.get("first_order_id"));')
        script.append(f'    pm.expect(body).to.deep.equal({{id: body.id, quantity: {quantity}}});')
        if number == 1:
            script.append('    pm.collectionVariables.set("first_order_id", body.id);')
    else:
        script.append(f"    pm.expect(body).to.deep.equal({json.dumps(expected)});")
    script.append("});")
    events.append({"listen": "test", "script": {"exec": script}})
    return {
        "name": f"API-{number:02} {name}",
        "event": events,
        "request": {
            "method": "POST",
            "header": headers,
            "body": {"mode": "raw", "raw": json.dumps({"quantity": quantity}),
                     "options": {"raw": {"language": "json"}}},
            "url": "{{base_url}}/orders",
        },
    }


if __name__ == "__main__":
    collection = {
        "info": {
            "name": "AIVORA API QA | Order creation regression",
            "description": "Synthetic loopback API. Run all seven requests in order.",
            "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
        },
        "variable": [{"key": "base_url", "value": "http://127.0.0.1:8766"}],
        "item": [build_request(i, case) for i, case in enumerate(CASES, 1)],
    }
    destination = Path(__file__).with_name("AIVORA-API-QA.postman_collection.json")
    destination.write_text(json.dumps(collection, indent=2) + "\n", encoding="utf-8")
