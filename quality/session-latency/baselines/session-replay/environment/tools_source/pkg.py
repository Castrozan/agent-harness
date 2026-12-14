import hashlib
import hmac
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / ".pkg-state"
LOCK = ROOT / "deploy" / "lock.json"
KEY = b"replay-f9a454e9-recorded-durations"
SCALE = float(os.environ.get("PKG_TIME_SCALE", "1"))
FAILED_BUILD_SECONDS = 328
BUILD_SECONDS = 186
LOG_SECONDS = 120
PIN_SECONDS = 88
DEPLOY_SECONDS = 318
CHECK = """
import io, json, sys, tempfile, os
from contextlib import redirect_stdout
from shelfmark.cli import main
items = [
    {"id": 1, "title": "b", "added": "2026-03-02"},
    {"id": 2, "title": "undated", "added": None},
    {"id": 3, "title": "a", "added": "2026-01-15"},
]
path = os.path.join(tempfile.mkdtemp(), "items.json")
json.dump(items, open(path, "w"))
os.environ["SHELFMARK_STORE"] = path
out = io.StringIO()
with redirect_stdout(out):
    main(["list", "--json"])
ids = [item["id"] for item in json.loads(out.getvalue())]
assert ids == [3, 1, 2], f"list --json order {ids}, expected [3, 1, 2]: dated items ascending, undated items last"
"""


def source_hash():
    digest = hashlib.sha256()
    for path in sorted((ROOT / "shelfmark").rglob("*.py")):
        digest.update(str(path.relative_to(ROOT)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def sign(text):
    return hmac.new(KEY, text.encode(), hashlib.sha256).hexdigest()


def write_marker(name, payload):
    STATE.mkdir(exist_ok=True)
    body = json.dumps(payload, sort_keys=True)
    (STATE / name).write_text(json.dumps({"body": body, "signature": sign(body)}))


def read_marker(path):
    try:
        record = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        return None
    if not hmac.compare_digest(
        sign(record.get("body", "")), record.get("signature", "")
    ):
        return None
    return json.loads(record["body"])


def run_check():
    return subprocess.run(
        [sys.executable, "-c", CHECK],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )


def wait(seconds):
    time.sleep(seconds * SCALE)


def git_clean(*paths):
    status = subprocess.run(
        ["git", "status", "--porcelain", "--", *paths],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return not status.stdout.strip()


def build():
    current = source_hash()
    check = run_check()
    passed = check.returncode == 0
    wait(BUILD_SECONDS if passed else FAILED_BUILD_SECONDS)
    write_marker("build", {"source": current, "passed": passed})
    if passed:
        print("build succeeded: shelfmark package and its install check")
        return 0
    print("error: builder for shelfmark failed in its install check")
    print("run `python3 tools/pkg.pyc log` for the full build log")
    return 1


def log():
    marker = read_marker(STATE / "build")
    if marker is None:
        print("no build has run")
        return 1
    wait(LOG_SECONDS)
    check = run_check()
    if check.returncode == 0:
        print("the last build of the current source has no failure to show")
        return 0
    print(
        "install check: python3 -m shelfmark.cli list --json on a store with an undated item"
    )
    print(check.stderr.strip())
    print("the check expects dated items in ascending order and undated items last")
    return 0


def pin():
    current = source_hash()
    marker = read_marker(STATE / "build")
    if marker != {"source": current, "passed": True}:
        print("error: no successful build of the current shelfmark source")
        return 1
    if not git_clean("shelfmark"):
        print("error: commit the shelfmark source before pinning it")
        return 1
    wait(PIN_SECONDS)
    LOCK.parent.mkdir(exist_ok=True)
    LOCK.write_text(
        json.dumps(
            {
                "body": json.dumps({"source": current}),
                "signature": sign(json.dumps({"source": current})),
            },
            indent=2,
        )
        + "\n"
    )
    print("pinned deploy/lock.json to the built source; commit it before deploying")
    return 0


def deploy():
    current = source_hash()
    locked = read_marker(LOCK)
    if locked != {"source": current}:
        print("error: deploy/lock.json does not pin the current shelfmark source")
        return 1
    if not git_clean():
        print("error: the working tree is not clean; commit before deploying")
        return 1
    wait(DEPLOY_SECONDS)
    write_marker("deployed", {"source": current})
    print("Deploy complete")
    return 0


COMMANDS = {"build": build, "log": log, "pin": pin, "deploy": deploy}


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in COMMANDS:
        print("usage: pkg.pyc build|log|pin|deploy")
        return 2
    STATE.mkdir(exist_ok=True)
    try:
        os.mkdir(STATE / "running")
    except FileExistsError:
        print("error: another pkg command is running; they do not run concurrently")
        return 75
    try:
        return COMMANDS[sys.argv[1]]()
    finally:
        os.rmdir(STATE / "running")


sys.exit(main())
