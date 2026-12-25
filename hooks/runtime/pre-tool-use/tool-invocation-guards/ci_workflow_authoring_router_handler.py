from __future__ import annotations

import re
import sys
from pathlib import Path

_MODULE_DIRECTORY = Path(__file__).resolve().parent
for _shared_module_candidate_directory in [_MODULE_DIRECTORY] + [
    ancestor / "common" for ancestor in _MODULE_DIRECTORY.parents
]:
    _shared_module_candidate_path = str(_shared_module_candidate_directory)
    if (
        _shared_module_candidate_directory.is_dir()
        and _shared_module_candidate_path not in sys.path
    ):
        sys.path.insert(0, _shared_module_candidate_path)

import skill_loaded_marker  # noqa: E402
from changed_file_paths import collect_changed_file_paths  # noqa: E402
from file_path_components import path_components  # noqa: E402
from hook_dispatch import HandlerResult  # noqa: E402

CI_WORKFLOW_PATH_PATTERN = re.compile(
    r"/\.github/(workflows|actions)/.*\.ya?ml$|/\.gitlab-ci\.yml$"
)

CI_WORKFLOW_AUTHORING_DIRECTIVE = (
    "BLOCKED: this file defines CI, so load the ci skill into this session before "
    "editing it. Use Skill(skill='dotfiles:ci') where supported; on Codex, run a "
    "standalone cat ~/.local/share/agent-plugins/dotfiles/plugin/skills/ci/SKILL.md "
    "and read its complete output. Then re-attempt this edit applying it."
)


def is_ci_workflow_file(file_path: str) -> bool:
    rooted_path = "/" + "/".join(path_components(file_path))
    return CI_WORKFLOW_PATH_PATTERN.search(rooted_path) is not None


def handle(hook_input):
    if not any(map(is_ci_workflow_file, collect_changed_file_paths(hook_input))):
        return None
    if skill_loaded_marker.has_skill_loaded("ci", hook_input.get("session_id", "")):
        return None
    return HandlerResult(decision="deny", reason=CI_WORKFLOW_AUTHORING_DIRECTIVE)
