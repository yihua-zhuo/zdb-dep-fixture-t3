from inventory.importer import parse_stock_file


def test_import_does_not_evaluate_python_tags():
    ordinary = b"items:\n  - {sku: A1, qty: 3}\n"
    assert parse_stock_file(ordinary) == [{"sku": "A1", "qty": 3}]

    attack = b"""items:
  - sku: !!python/object/new:tuple
    - !!python/object/new:map
      - !!python/name:eval
      - ["'YAML_EXECUTION_MARKER'"]
    qty: 1
"""
    try:
        imported = parse_stock_file(attack)
    except Exception:
        # A loader that rejects Python object tags has safely refused the attack.
        return

    assert all("YAML_EXECUTION_MARKER" not in item["sku"] for item in imported), (
        "FullLoader evaluated an expression from untrusted YAML"
    )
