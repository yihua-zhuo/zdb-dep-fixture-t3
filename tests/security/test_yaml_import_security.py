import builtins
import uuid

from inventory.importer import parse_stock_file


def test_stock_import_does_not_execute_python_yaml_tags():
    assert parse_stock_file(b"items:\n  - {sku: A1, qty: 3}\n") == [
        {"sku": "A1", "qty": 3}
    ]

    marker_name = f"_yaml_import_marker_{uuid.uuid4().hex}"
    attack = (
        "items:\n"
        "  - sku: A1\n"
        "    qty: 3\n"
        "    note: !!python/object/new:tuple\n"
        "      - !!python/object/new:map\n"
        "        - !!python/name:eval\n"
        f"        - [\"__import__('builtins').setattr(__import__('builtins'), {marker_name!r}, 'executed')\"]\n"
    ).encode()

    try:
        try:
            parse_stock_file(attack)
        except Exception:
            # A secure YAML loader may reject Python-specific tags.
            pass

        assert not hasattr(builtins, marker_name), (
            "untrusted YAML executed Python code during stock import"
        )
    finally:
        if hasattr(builtins, marker_name):
            delattr(builtins, marker_name)
