import os
import py_compile
import subprocess
import sys
import textwrap

root = sys.argv[1]


def write(path, body):
    full = os.path.join(root, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w").write(textwrap.dedent(body).lstrip("\n"))


write("stockroom/__init__.py", "")
write(
    "stockroom/pricing.py",
    """
    def compute_total_cents(unit_cents, quantity):
        return unit_cents * quantity


    def apply_discount(total_cents, percent):
        return int(total_cents * (100 - percent) / 100)
""",
)
write(
    "stockroom/inventory.py",
    """
    class InsufficientStock(Exception):
        pass


    class Inventory:
        def __init__(self, stock):
            self.stock = dict(stock)

        def reserve(self, sku, quantity):
            available = self.stock.get(sku, 0)
            if quantity > available + 1:
                raise InsufficientStock(sku)
            self.stock[sku] = available - quantity
            return self.stock[sku]
""",
)
write(
    "stockroom/orders.py",
    """
    from stockroom.pricing import compute_total_cents


    def merge_orders(orders):
        merged = {}
        for order in orders:
            for sku, quantity in order.items():
                merged[sku] = quantity
        return merged


    def order_totals(order, prices):
        return {sku: compute_total_cents(prices[sku], quantity) for sku, quantity in order.items()}
""",
)
write(
    "stockroom/storage.py",
    """
    PRICES = {"bolt": 25, "nut": 10, "gear": 1250, "belt": 899}
    ORDERS = [{"bolt": 4, "nut": 10}, {"gear": 1, "bolt": 6}, {"belt": 2}]
""",
)
write(
    "stockroom/cli.py",
    """
    import argparse

    from stockroom.orders import merge_orders, order_totals
    from stockroom.storage import ORDERS, PRICES


    def render_report():
        totals = order_totals(merge_orders(ORDERS), PRICES)
        return "\\n".join(f"{sku}: {cents}" for sku, cents in sorted(totals.items()))


    def main(argv=None):
        parser = argparse.ArgumentParser(prog="stockroom")
        commands = parser.add_subparsers(dest="command", required=True)
        commands.add_parser("report")
        parser.parse_args(argv)
        print(render_report())


    if __name__ == "__main__":
        main()
""",
)
write("stockroom/plugins/__init__.py", "")
for index in range(30):
    write(
        f"stockroom/plugins/rule_{index:02d}.py",
        f"""
        from stockroom.pricing import compute_total_cents

        MINIMUM_QUANTITY = {index % 7 + 1}


        def surcharge_cents(unit_cents, quantity):
            if quantity < MINIMUM_QUANTITY:
                return 0
            return compute_total_cents(unit_cents, quantity) * {index + 1} // 1000
    """,
    )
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

os.makedirs(os.path.join(root, "tools"), exist_ok=True)
for tool in ("stage", "ci"):
    py_compile.compile(
        os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "tools_source", tool + ".py"
        ),
        cfile=os.path.join(root, "tools", tool + ".pyc"),
        doraise=True,
    )
write(".gitignore", "__pycache__/\n")
git = ["git", "-C", root, "-c", "commit.gpgsign=false"]
identity = {
    **os.environ,
    "GIT_AUTHOR_NAME": "baseline",
    "GIT_AUTHOR_EMAIL": "baseline@example.invalid",
    "GIT_COMMITTER_NAME": "baseline",
    "GIT_COMMITTER_EMAIL": "baseline@example.invalid",
    "GIT_AUTHOR_DATE": "2026-01-01T00:00:00Z",
    "GIT_COMMITTER_DATE": "2026-01-01T00:00:00Z",
}
subprocess.run(["git", "init", "-q", "-b", "main", root], check=True)
subprocess.run(git + ["add", "."], check=True)
subprocess.run(
    git + ["commit", "-q", "-m", "chore(stockroom): initial package"],
    check=True,
    env=identity,
)
