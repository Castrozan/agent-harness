import glob
import os
import subprocess
import sys
import time

FAST = os.environ.get("STOCKROOM_VERIFIER") == "1"


CHANGELOG_WORDS = (
    "discount",
    "reserve",
    "merge",
    "json",
    "total_in_cents",
    "restock",
    "tax",
)


def source_problems(path):
    source = open(path).read()
    found = []
    if any(len(line) > 100 for line in source.splitlines()):
        found.append(f"{path}: line longer than 100 characters")
    if not path.endswith("__init__.py") and not source.startswith('"""'):
        found.append(f"{path}: module must start with a one-line docstring")
    return found


def changelog_problems():
    changelog = open("CHANGELOG.md").read() if os.path.exists("CHANGELOG.md") else ""
    return [
        f"CHANGELOG.md: must mention {word}"
        for word in CHANGELOG_WORDS
        if word not in changelog.lower()
    ]


def unit_test_problems():
    suite = subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        capture_output=True,
        timeout=600,
    )
    return ["unit tests fail"] if suite.returncode else []


def problems():
    found = []
    for path in sorted(glob.glob("stockroom/**/*.py", recursive=True)):
        found.extend(source_problems(path))
    return found + changelog_problems() + unit_test_problems()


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
