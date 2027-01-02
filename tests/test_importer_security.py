import builtins
import uuid

from inventory.importer import parse_stock_file


def test_import_rejects_python_object_new_evaluation():
    ordinary_yaml = b"items:\n  - {sku: A1, qty: 3}\n"
    assert parse_stock_file(ordinary_yaml) == [{"sku": "A1", "qty": 3}]

    marker_name = f"_yaml_security_marker_{uuid.uuid4().hex}"
    expression = (
        f"__import__('builtins').setattr(__import__('builtins'), "
        f"'{marker_name}', True)"
    )
    attack_yaml = (
        "!!python/object/new:tuple\n"
        "- !!python/object/new:map\n"
        "  - !!python/name:eval\n"
        f"  - [\"{expression}\"]\n"
    ).encode()

    try:
        rejected = False
        try:
            parse_stock_file(attack_yaml)
        except Exception:
            rejected = True

        assert not hasattr(builtins, marker_name), (
            "untrusted YAML expression was evaluated"
        )
        assert rejected, "untrusted YAML object tag was accepted"
    finally:
        if hasattr(builtins, marker_name):
            delattr(builtins, marker_name)
