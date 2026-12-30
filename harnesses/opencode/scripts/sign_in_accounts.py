import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

MANAGED_CREDENTIAL_PREFIX = "cred_agenix_"
INTEGRATIONS = ("opencode-go", "opencode")


def run_auth(binary: str, *arguments: str, stdin: str | None = None) -> str:
    environment = {
        name: value
        for name, value in os.environ.items()
        if name not in ("OPENCODE_API_KEY", "OPENCODE_CONFIG")
    }
    completed = subprocess.run(
        [binary, "auth", *arguments, "--standalone"],
        input=stdin,
        stdin=subprocess.DEVNULL if stdin is None else None,
        capture_output=True,
        text=True,
        env=environment,
        timeout=20,
    )
    if completed.returncode != 0:
        raise RuntimeError(f"auth {arguments[0]} exited {completed.returncode}")
    return completed.stdout


def wanted_credentials(accounts: list[str]) -> list[dict]:
    credentials = []
    for account in accounts:
        label, _, key_file = account.partition("=")
        path = Path(key_file)
        if not path.is_file():
            continue
        key = path.read_text().strip()
        fingerprint = hashlib.sha256(key.encode()).hexdigest()[:12]
        for integration in INTEGRATIONS:
            credentials.append(
                {
                    "id": f"{MANAGED_CREDENTIAL_PREFIX}{integration}_{fingerprint}",
                    "integrationID": integration,
                    "label": label,
                    "active": False,
                    "value": {"type": "key", "key": key},
                }
            )
    return credentials


def sign_in(binary: str, accounts: list[str]) -> None:
    wanted = wanted_credentials(accounts)
    if not wanted:
        return
    stored = json.loads(run_auth(binary, "export") or "[]")
    stored_ids = {credential["id"] for credential in stored}
    missing = [credential for credential in wanted if credential["id"] not in stored_ids]
    if not missing:
        return
    run_auth(binary, "import", stdin=json.dumps(missing))
    for replacement in missing:
        for previous in stored:
            if (
                previous["id"].startswith(MANAGED_CREDENTIAL_PREFIX)
                and previous["integrationID"] == replacement["integrationID"]
                and previous["label"] == replacement["label"]
            ):
                if previous.get("active"):
                    run_auth(binary, "switch", replacement["integrationID"], replacement["id"])
                run_auth(binary, "logout", previous["integrationID"], previous["id"])


def main() -> None:
    binary, *accounts = sys.argv[1:]
    try:
        sign_in(binary, accounts)
    except (OSError, ValueError, KeyError, RuntimeError, subprocess.TimeoutExpired) as error:
        reason = type(error).__name__ if isinstance(error, subprocess.TimeoutExpired) else error
        print(f"opencode: could not sign in the agenix accounts: {reason}", file=sys.stderr)


if __name__ == "__main__":
    main()
