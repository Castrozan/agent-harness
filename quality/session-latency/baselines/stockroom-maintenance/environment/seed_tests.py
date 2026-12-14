def write_seed_tests(write):
    write("tests/__init__.py", "")
    write(
        "tests/test_pricing.py",
        """
        import unittest

        from stockroom.pricing import apply_discount


        class DiscountTest(unittest.TestCase):
            def test_discount_rounds_half_up(self):
                self.assertEqual(apply_discount(999, 50), 500)
                self.assertEqual(apply_discount(1000, 15), 850)
    """,
    )
    write(
        "tests/test_inventory.py",
        """
        import unittest

        from stockroom.inventory import InsufficientStock, Inventory


        class ReserveTest(unittest.TestCase):
            def test_cannot_reserve_more_than_available(self):
                inventory = Inventory({"bolt": 3})
                with self.assertRaises(InsufficientStock):
                    inventory.reserve("bolt", 4)
                self.assertEqual(inventory.reserve("bolt", 3), 0)
    """,
    )
    write(
        "tests/test_orders.py",
        """
        import unittest

        from stockroom.orders import merge_orders


        class MergeTest(unittest.TestCase):
            def test_quantities_of_repeated_skus_add_up(self):
                self.assertEqual(merge_orders([{"bolt": 4}, {"bolt": 6, "nut": 1}]), {"bolt": 10, "nut": 1})
    """,
    )
    write(
        "tests/test_plugins.py",
        """
        import importlib
        import time
        import unittest


        class PluginTest(unittest.TestCase):
            def test_every_rule_computes_a_surcharge(self):
                for index in range(30):
                    module = importlib.import_module(f"stockroom.plugins.rule_{index:02d}")
                    time.sleep(0.1)
                    self.assertGreaterEqual(module.surcharge_cents(1000, 10), 0)
    """,
    )
