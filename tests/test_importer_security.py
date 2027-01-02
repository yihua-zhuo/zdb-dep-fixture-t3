import yaml

from inventory.importer import parse_stock_file


def test_stock_import_does_not_evaluate_python_object_new_tags():
    ordinary_items = parse_stock_file(b"items:\n  - {sku: A1, qty: 3}\n")
    assert ordinary_items == [{"sku": "A1", "qty": 3}]

    attack = b"""items:
  - sku: !!python/object/new:tuple
    - !!python/object/new:map
      - !!python/name:eval
      - ["'PYTHON_OBJECT_NEW_MARKER'"]
    qty: 3
"""
    try:
        imported_items = parse_stock_file(attack)
    except yaml.YAMLError:
        imported_items = []

    assert all(
        "PYTHON_OBJECT_NEW_MARKER" not in item["sku"] for item in imported_items
    ), "python/object/new input was evaluated"
