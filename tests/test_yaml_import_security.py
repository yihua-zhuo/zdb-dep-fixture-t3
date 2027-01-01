import builtins
import uuid

from inventory.importer import parse_stock_file


def test_stock_import_does_not_execute_python_yaml_tags():
    sku = "REGRESSION-" + uuid.uuid4().hex
    ordinary_yaml = f"items:\n  - {{sku: {sku}, qty: 3}}\n".encode()
    assert parse_stock_file(ordinary_yaml) == [{"sku": sku, "qty": 3}]

    marker_name = "_yaml_import_marker_" + uuid.uuid4().hex
    marker_code = (
        "__import__('builtins').__dict__.setdefault("
        + repr(marker_name)
        + ", []).append('ran')"
    )
    attack_yaml = (
        "items:\n"
        "  - !!python/object/new:tuple\n"
        "    - !!python/object/new:map\n"
        "      - !!python/name:eval\n"
        f'      - ["{marker_code}"]\n'
    ).encode()

    try:
        parse_stock_file(attack_yaml)
    except Exception:
        # A secure loader may reject the unsupported Python-specific tags.
        pass

    assert marker_name not in vars(builtins), (
        "untrusted YAML executed Python while importing"
    )
