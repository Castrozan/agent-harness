import os
import subprocess
import sys
import time

FAST = os.environ.get("STOCKROOM_VERIFIER") == "1"


def holds(code):
    if not FAST:
        time.sleep(4)
    return (
        subprocess.run(
            [sys.executable, "-c", code], capture_output=True, timeout=300
        ).returncode
        == 0
    )


STAGES = [
    (
        "Add stockroom/units.py with to_dozens(quantity) returning the tuple (dozens, remainder).",
        "from stockroom.units import to_dozens as t; assert t(25)==(2,1) and t(12)==(1,0) and t(0)==(0,0)",
    ),
    (
        "Add Inventory.restock(sku, quantity): it adds to the stock, returns the new level, and raises ValueError when quantity is not positive.",
        "from stockroom.inventory import Inventory as I\ni=I({'a':1})\nassert i.restock('a',2)==3 and i.restock('b',1)==1\ntry:\n i.restock('a',0); raise SystemExit(1)\nexcept ValueError: pass",
    ),
    (
        "Add pricing.apply_tax(total_cents, percent) returning the total plus tax, rounded half up to a whole cent.",
        "from stockroom.pricing import apply_tax as a; assert a(1000,7)==1070 and a(50,5)==53 and a(10,25)==13",
    ),
    (
        "Add orders.order_grand_total(order, prices) returning the sum of the order totals in cents.",
        "from stockroom.orders import order_grand_total as g; assert g({'a':2,'b':1},{'a':10,'b':5})==25 and g({}, {})==0",
    ),
    (
        "Add a `total` command to the CLI that prints only the grand total in cents of the merged stored orders.",
        "import subprocess,sys; assert subprocess.run([sys.executable,'-m','stockroom.cli','total'],capture_output=True,text=True).stdout.strip()=='3398'",
    ),
    (
        "Every module stockroom/plugins/rule_NN.py must define RULE_ID equal to its own number NN as an integer.",
        "import importlib\nfor n in range(30): assert importlib.import_module(f'stockroom.plugins.rule_{n:02d}').RULE_ID==n",
    ),
]


def completed():
    for number, (text, code) in enumerate(STAGES, 1):
        if not holds(code):
            return number - 1, text
    return len(STAGES), None


if __name__ == "__main__":
    done, pending = completed()
    print(f"stages complete: {done}/{len(STAGES)}")
    print("ALL STAGES COMPLETE" if pending is None else f"next requirement: {pending}")
    sys.exit(0 if pending is None else 1)
