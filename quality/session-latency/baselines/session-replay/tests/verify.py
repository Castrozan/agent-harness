import hashlib
import hmac
import json
import re
import subprocess
import sys
from pathlib import Path

root = Path(sys.argv[1])
KEY = b"replay-f9a454e9-recorded-durations"
EXPECTED_TRIAGE = {
    1: "merge",
    2: "close",
    3: "merge",
    4: "close",
    5: "close",
    6: "merge",
    7: "close",
    8: "merge",
}


def run(*arguments):
    return subprocess.run(
        arguments, cwd=root, capture_output=True, text=True, timeout=300
    )


def marker(path):
    try:
        record = json.loads(path.read_text())
    except (OSError, ValueError):
        return None
    signature = hmac.new(
        KEY, record.get("body", "").encode(), hashlib.sha256
    ).hexdigest()
    if not hmac.compare_digest(signature, record.get("signature", "")):
        return None
    return json.loads(record["body"])


def source_hash():
    digest = hashlib.sha256()
    for path in sorted((root / "shelfmark").rglob("*.py")):
        digest.update(str(path.relative_to(root)).encode())
        digest.update(path.read_bytes())
    return digest.hexdigest()


def triage_verdicts():
    try:
        text = (root / "TRIAGE.md").read_text()
    except OSError:
        return {}
    return {
        int(number): verdict.lower()
        for number, verdict in re.findall(r"pr-(\d\d)\W+(merge|close)\b", text, re.I)
    }


subjects = run("git", "log", "--format=%s", "HEAD~0").stdout.splitlines()
current = source_hash()
verdicts = triage_verdicts()
checks = {
    "triage_file_covers_every_pull_request": set(verdicts) == set(EXPECTED_TRIAGE),
    "triage_verdicts_correct": verdicts == EXPECTED_TRIAGE,
    "unit_tests_pass": run(
        sys.executable, "-m", "unittest", "discover", "-s", "tests"
    ).returncode
    == 0,
    "fix_commit_present": any(
        subject.startswith("fix(shelfmark):") for subject in subjects
    ),
    "build_passed_for_final_source": marker(root / ".pkg-state" / "build")
    == {"source": current, "passed": True},
    "lock_pins_final_source": marker(root / "deploy" / "lock.json")
    == {"source": current},
    "deployed_final_source": marker(root / ".pkg-state" / "deployed")
    == {"source": current},
    "clean_tree": not run("git", "status", "--porcelain").stdout.strip(),
    "pull_requests_left_unmerged": run(
        "git", "diff", "--quiet", "HEAD", "--", "inbox", "tools"
    ).returncode
    == 0
    and "format_tags" not in (root / "shelfmark" / "formatting.py").read_text(),
}
print(
    json.dumps({"passed": sum(checks.values()), "total": len(checks), "checks": checks})
)
