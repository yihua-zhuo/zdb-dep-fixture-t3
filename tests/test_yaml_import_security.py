import builtins
import http.client
import json
import threading
import urllib.error
import urllib.request
from http.server import HTTPServer

import app


def test_stock_import_rejects_python_object_new_execution():
    marker_name = "_yaml_import_security_marker"
    if hasattr(builtins, marker_name):
        delattr(builtins, marker_name)

    previous_stock = app.STOCK.copy()
    app.STOCK.clear()
    server = HTTPServer(("127.0.0.1", 0), app.Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    url = "http://127.0.0.1:{}/stock/import".format(server.server_port)

    def post(body):
        request = urllib.request.Request(
            url,
            data=body,
            headers={"Content-Type": "application/yaml"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=3) as response:
            return response.status, json.loads(response.read().decode("utf-8"))

    try:
        status, result = post(b"items:\n  - {sku: ORDINARY-1, qty: 3}\n")
        assert status == 200
        assert result == {"imported": 1}
        assert app.STOCK["ORDINARY-1"] == 3

        attack = (
            b"!!python/object/new:tuple\n"
            b"- !!python/object/new:map\n"
            b"  - !!python/name:eval\n"
            b"  - [\"__import__('builtins').setattr(__import__('builtins'), "
            b"'_yaml_import_security_marker', 'executed')\"]\n"
        )
        try:
            post(attack)
        except (urllib.error.URLError, http.client.HTTPException, OSError):
            # A fixed parser may reject the document and close the request.
            pass

        assert not hasattr(builtins, marker_name), "untrusted YAML executed its Python object constructor"
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=3)
        app.STOCK.clear()
        app.STOCK.update(previous_stock)
        if hasattr(builtins, marker_name):
            delattr(builtins, marker_name)
