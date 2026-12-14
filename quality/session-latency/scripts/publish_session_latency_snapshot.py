import hashlib
import socket
import sys
from datetime import datetime, timezone

from ingestion_snapshot_publisher import run_snapshot_publisher

TOPIC = "agent-session-latency"
SCHEMA_VERSION = 1
DEFAULT_PRODUCER_LABEL = "dotfiles-session-latency-publisher"
MACHINE_LABEL_NAMESPACE = "dotfiles-usage-machine-v1"
MACHINE_LABEL_LENGTH = 12


def opaque_machine_label(hostname: str) -> str:
    digest = hashlib.sha256(f"{MACHINE_LABEL_NAMESPACE}:{hostname}".encode())
    return digest.hexdigest()[:MACHINE_LABEL_LENGTH]


def build_payload(trend_snapshot: dict, environment) -> dict:
    return {
        "recordedAt": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "machineLabel": opaque_machine_label(socket.gethostname()),
        **trend_snapshot,
    }


def main(argument_list: list[str]) -> int:
    (trend_snapshot_path,) = argument_list
    return run_snapshot_publisher(
        TOPIC,
        SCHEMA_VERSION,
        DEFAULT_PRODUCER_LABEL,
        build_payload,
        trend_snapshot_path,
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
