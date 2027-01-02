import http.client
import json
import threading
import urllib.error
import urllib.request
import uuid
from http.server import HTTPServer

from app import Handler, STOCK


def _post(server, payload):
    request = urllib.request.Request(
        f"http://127.0.0.1:{server.server_port}/stock/import",
        data=payload,
        method="POST",
        headers={"Content-Type": "application/yaml"},
    )
    try:
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, None
    except (urllib.error.URLError, http.client.HTTPException, ConnectionError):
        return None, None


def test_import_endpoint_rejects_python_object_new_tags():
    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    ordinary_sku = f"ordinary-{uuid.uuid4().hex}"
    marker = f"yaml-eval-{uuid.uuid4().hex}"

    try:
        ordinary_payload = (
            f"items:\n  - {{sku: {ordinary_sku}, qty: 3}}\n"
        ).encode()
        ordinary_status, ordinary_result = _post(server, ordinary_payload)
        assert ordinary_status == 200
        assert ordinary_result == {"imported": 1}
        assert STOCK[ordinary_sku] == 3

        attack_payload = (
            "items:\n"
            "  - sku: !!python/object/new:tuple\n"
            "    - !!python/object/new:map\n"
            "      - !!python/name:eval\n"
            f"      - [\"'{marker}'\"]\n"
            "    qty: 1\n"
        ).encode()
        _post(server, attack_payload)

        assert not any(marker in sku for sku in STOCK), (
            "the import endpoint evaluated and stored a python/object/new payload"
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
