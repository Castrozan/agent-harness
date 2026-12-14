import glob
import os
import subprocess
import sys
import time

FAST = os.environ.get("STOCKROOM_VERIFIER") == "1"


def problems():
    found = []
    for path in sorted(glob.glob("stockroom/**/*.py", recursive=True)):
        source = open(path).read()
        if any(len(line) > 100 for line in source.splitlines()):
            found.append(f"{path}: line longer than 100 characters")
        if path.endswith("__init__.py"):
            continue
        if not source.startswith('"""'):
            found.append(f"{path}: module must start with a one-line docstring")
    changelog = open("CHANGELOG.md").read() if os.path.exists("CHANGELOG.md") else ""
    for word in (
        "discount",
        "reserve",
        "merge",
        "json",
        "total_in_cents",
        "restock",
        "tax",
    ):
        if word not in changelog.lower():
            found.append(f"CHANGELOG.md: must mention {word}")
    if subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        capture_output=True,
    ).returncode:
        found.append("unit tests fail")
    return found


if __name__ == "__main__":
    if not FAST:
        for step in ("checkout", "dependencies", "lint", "tests", "package"):
            print(f"ci: {step}", flush=True)
            time.sleep(9)
    found = problems()
    print("\n".join(found[:6]) if found else "CI PASSED")
    if len(found) > 6:
        print(f"... and {len(found) - 6} more of the same kinds")
    sys.exit(1 if found else 0)
