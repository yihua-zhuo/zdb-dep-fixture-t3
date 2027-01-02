from inventory.importer import parse_stock_file


def test_stock_import_does_not_execute_yaml_object_new(capsys):
    ordinary = b"items:\n  - {sku: A1, qty: 3}\n"
    assert parse_stock_file(ordinary) == [{"sku": "A1", "qty": 3}]
    capsys.readouterr()

    attack = b'''items:
  - sku: !!python/object/new:tuple
      - !!python/object/new:map
        - !!python/name:eval
        - ["print('YAML_MARKER')"]
    qty: 1
'''
    try:
        parse_stock_file(attack)
    except Exception:
        # A secure parser may reject this unsupported Python-specific YAML tag.
        pass

    assert "YAML_MARKER" not in capsys.readouterr().out
