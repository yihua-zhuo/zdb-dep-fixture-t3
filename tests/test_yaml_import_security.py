import builtins
import http.client
import json
import threading
import urllib.error
import urllib.request
import uuid
from http.server import HTTPServer

import pytest

import app


@pytest.fixture
def import_service():
    server = HTTPServer(("127.0.0.1", 0), app.Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)


def post_yaml(base_url, body):
    request = urllib.request.Request(
        f"{base_url}/stock/import",
        data=body,
        headers={"Content-Type": "application/x-yaml"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=2) as response:
        return json.loads(response.read())


def test_stock_import_does_not_execute_python_object_tags(import_service):
    sku = f"SEC-{uuid.uuid4().hex}"
    normal_result = post_yaml(
        import_service,
        f"items:\n  - {{sku: {sku}, qty: 3}}\n".encode(),
    )
    assert normal_result == {"imported": 1}
    assert app.STOCK[sku] == 3

    marker_name = f"_yaml_cve_14343_{uuid.uuid4().hex}"
    marker_value = uuid.uuid4().hex
    expression = "setattr(__import__('builtins'), %r, %r)" % (marker_name, marker_value)
    attack = (
        "items: []\n"
        "probe: !!python/object/new:tuple\n"
        "- !!python/object/new:map\n"
        "  - !!python/name:builtins.eval\n"
        "  -\n"
        f"    - {json.dumps(expression)}\n"
    ).encode()

    try:
        try:
            post_yaml(import_service, attack)
        except (urllib.error.URLError, http.client.HTTPException, OSError):
            # A secure parser may reject the tagged document and close the request.
            pass
        assert not hasattr(builtins, marker_name), (
            "untrusted YAML executed a Python expression during import"
        )
    finally:
        if hasattr(builtins, marker_name):
            delattr(builtins, marker_name)
