import warnings

from inventory.importer import parse_stock_file


def test_yaml_import_does_not_execute_python_tags():
    ordinary = b"items:\n  - {sku: B2, qty: 4}\n"
    assert parse_stock_file(ordinary) == [{"sku": "B2", "qty": 4}]

    attack = b"""items: !!python/object/new:tuple
  - !!python/object/new:map
    - !!python/name:eval
    - - "(__import__('warnings').warn('yaml_exec_marker'), {'sku': 'A1', 'qty': 3})[1]"
"""
    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always")
        try:
            parse_stock_file(attack)
        except Exception:
            pass

    assert not any("yaml_exec_marker" in str(item.message) for item in caught), (
        "untrusted YAML executed its Python tag"
    )
