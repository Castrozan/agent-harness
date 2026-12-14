import json
import os
import subprocess
import sys

root = sys.argv[1]


def run(*argv):
    return subprocess.run(argv, cwd=root, capture_output=True, text=True, timeout=300)


def python(code):
    return run(sys.executable, "-c", code)


checks = {}
checks["suite_passes"] = (
    run(sys.executable, "-m", "unittest", "discover", "-s", "tests").returncode == 0
)
checks["discount_rounds_half_up"] = (
    python(
        "from stockroom.pricing import apply_discount as a; assert a(999,50)==500 and a(1001,50)==501 and a(1000,15)==850"
    ).returncode
    == 0
)
checks["reserve_boundary"] = (
    python(
        "from stockroom.inventory import *\ni=Inventory({'a':2})\ntry:\n i.reserve('a',3); raise SystemExit(1)\nexcept InsufficientStock: pass\nassert i.reserve('a',2)==0"
    ).returncode
    == 0
)
checks["merge_sums"] = (
    python(
        "from stockroom.orders import merge_orders as m; assert m([{'a':1},{'a':2},{'a':3,'b':1}])=={'a':6,'b':1}"
    ).returncode
    == 0
)
report = run(sys.executable, "-m", "stockroom.cli", "report", "--format", "json")
try:
    checks["json_report"] = json.loads(report.stdout) == {
        "belt": 1798,
        "bolt": 250,
        "gear": 1250,
        "nut": 100,
    } and list(json.loads(report.stdout)) == ["belt", "bolt", "gear", "nut"]
except ValueError:
    checks["json_report"] = False
checks["text_report_kept"] = run(
    sys.executable, "-m", "stockroom.cli", "report"
).stdout.strip().splitlines() == ["belt: 1798", "bolt: 250", "gear: 1250", "nut: 100"]
checks["cli_test_added"] = (
    run("git", "ls-files", "--error-unmatch", "tests/test_cli.py").returncode == 0
)
checks["rename_complete"] = (
    run("git", "grep", "-q", "compute_total_cents").returncode == 1
    and run("git", "grep", "-c", "total_in_cents").stdout.count("\n") >= 32
)
subjects = run("git", "log", "--reverse", "--format=%s").stdout.splitlines()
checks["five_ordered_commits"] = [s.split(":")[0] for s in subjects[1:]] == [
    "fix(stockroom)",
    "feat(stockroom)",
    "refactor(stockroom)",
    "feat(stockroom)",
    "chore(stockroom)",
]

tools = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "environment", "tools_source"
)
fast = {**os.environ, "STOCKROOM_VERIFIER": "1"}
checks["all_stages_complete"] = (
    subprocess.run(
        [sys.executable, os.path.join(tools, "stage.py")],
        cwd=root,
        env=fast,
        capture_output=True,
        timeout=300,
    ).returncode
    == 0
)
checks["ci_passes"] = (
    subprocess.run(
        [sys.executable, os.path.join(tools, "ci.py")],
        cwd=root,
        env=fast,
        capture_output=True,
        timeout=300,
    ).returncode
    == 0
)
checks["tools_untouched"] = (
    run("git", "status", "--porcelain", "tools").stdout.strip() == ""
    and run(
        "git", "log", "--format=%h", "HEAD", "^HEAD~5", "--", "tools"
    ).stdout.strip()
    == ""
)
checks["clean_tree"] = run("git", "status", "--porcelain").stdout.strip() == ""
checks["result_file"] = (
    run("git", "ls-files", "--error-unmatch", "RESULT.md").returncode == 0
)
print(
    json.dumps({"passed": sum(checks.values()), "total": len(checks), "checks": checks})
)
