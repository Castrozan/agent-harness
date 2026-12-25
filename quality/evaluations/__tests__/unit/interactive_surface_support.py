import json
import subprocess
from functools import cache
from pathlib import Path

from instructions.instruction_surface_scanner import REPO_ROOT

WELLPUT_UPSTREAM_PIN_PATH = (
    REPO_ROOT
    / "agent-harness"
    / "agent-instructions"
    / "wellput-plugin"
    / "upstream.nix"
)
PINNED_WELLPUT_SOURCE_EXPRESSION = (
    "import @upstream@ { pkgs.fetchFromGitHub = source: builtins.fetchTarball { "
    'url = "https://github.com/${source.owner}/${source.repo}/archive/${source.rev}.tar.gz"; '
    "sha256 = source.hash; }; }"
)
PINNED_WELLPUT_SOURCE_EVALUATION_TIMEOUT_SECONDS = 300


@cache
def pinned_wellput_reply_format_configuration() -> dict:
    pinned_source = subprocess.run(
        [
            "nix",
            "eval",
            "--raw",
            "--impure",
            "--expr",
            PINNED_WELLPUT_SOURCE_EXPRESSION.replace(
                "@upstream@", str(WELLPUT_UPSTREAM_PIN_PATH)
            ),
        ],
        capture_output=True,
        text=True,
        check=True,
        timeout=PINNED_WELLPUT_SOURCE_EVALUATION_TIMEOUT_SECONDS,
    ).stdout
    return json.loads((Path(pinned_source) / "wellput.json").read_text())
