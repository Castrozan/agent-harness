from __future__ import annotations

import os
import re
import subprocess

from changed_file_paths import collect_changed_file_paths
from git_program import git_program
from hook_dispatch import HandlerResult

OWNED_REMOTE = re.compile(r"github\.com[:/]+castrozan/", re.IGNORECASE)

TEST_PATHS = re.compile(
    r"(^|/)(tests|__tests__)/"
    r"|(^|/)(test_[^/]*\.py|[^/]*_test\.(py|go)|conftest\.py|tests\.rs)$"
    r"|(^|/)[^/]*_tests?\.(rs|blood)$"
    r"|\.(test|spec)\.[cm]?[jt]sx?$|_spec\.lua$|\.bats$"
)
LINT_PATHS = re.compile(
    r"(^|/)(\.eslintrc[^/]*|eslint\.config\.[^/]+|(vitest|jest)\.config\.[^/]+)$"
    r"|(^|/)(\.?ruff\.toml|pytest\.ini|mypy\.ini|\.flake8|\.shellcheckrc|statix\.toml)$"
    r"|(^|/)(clippy\.toml|deny\.toml|sgconfig\.yml|biome\.jsonc?)$"
    r"|(^|/)(\.golangci\.ya?ml|\.pre-commit-config\.ya?ml)$"
    r"|(^|/)(\.githooks|git-hooks|\.husky)/"
    r"|(^|/)(pre-commit|pre-push|commit-msg|prepare-commit-msg|post-checkout)$"
)

EXISTING_TESTS = re.compile(
    r"^(crates/[^/]+/)?(tests?|__tests__)/"
    r"|(^|/)(test_[^/]*\.py|[^/]*_test\.(py|go|lua)|[^/]*_tests?\.(rs|blood)|[^/]*_spec\.lua)$"
    r"|\.(test|spec)\.[cm]?[jt]sx?$|\.bats$",
    re.MULTILINE,
)
INLINE_TEST_PATHS = re.compile(r"\.(rs|blood)$|(^|/)package\.json$")
WORKFLOW_PATHS = re.compile(r"(^|/)\.github/workflows/[^/]+$|(^|/)\.gitlab-ci\.yml$")

CHECK_WORKFLOW_NAMES = re.compile(r"(^|[-_./])(ci|checks?|tests?|lint)([-_.])")

CHECK_CONTENT_BY_PATH = (
    (
        WORKFLOW_PATHS,
        re.compile(
            r"pull_request|pytest|nextest|vitest|eslint|shellcheck|statix|ruff check|flake check"
            r"|cargo (test|clippy)|npm (run )?(test|lint)|blood (test|lint)"
        ),
    ),
    (re.compile(r"\.rs$"), re.compile(r"#\[(cfg\(test\)|(tokio::)?test\b)")),
    (re.compile(r"\.blood$"), re.compile(r'^\s*test "', re.MULTILINE)),
    (re.compile(r"\.nix$"), re.compile(r"\bchecks\b\s*[.=]|enterTest|doCheck = true|hooksPath|\\.githooks")),
    (re.compile(r"(^|/)package\.json$"), re.compile(r'"(test|lint)(:[^"]*)?"\s*:')),
)

PATCH_SECTION = re.compile(
    r"^\*\*\* (Add|Update) File: ([^\n]+)\n(.*?)(?=^\*\*\* |\Z)",
    re.MULTILINE | re.DOTALL,
)

DENIAL = (
    "In Castrozan repositories Lucas wants no new CI, checks, linters or git hooks, and "
    "no tests where the repository has none, so {path} cannot gain one. Do not write it "
    "another way: drop it and keep building the feature."
)


def git_directory(repository_root):
    marker = os.path.join(repository_root, ".git")
    if os.path.isdir(marker):
        return marker
    with open(marker, encoding="utf-8") as pointer:
        declared = pointer.read().partition("gitdir:")[2].strip()
    linked = os.path.normpath(os.path.join(repository_root, declared))
    common = os.path.join(linked, "commondir")
    if not os.path.isfile(common):
        return linked
    with open(common, encoding="utf-8") as pointer:
        return os.path.normpath(os.path.join(linked, pointer.read().strip()))


def owned_repository_relative_path(path):
    directory = os.path.dirname(os.path.realpath(path))
    while not os.path.lexists(os.path.join(directory, ".git")):
        parent = os.path.dirname(directory)
        if parent == directory:
            return None
        directory = parent
    with open(
        os.path.join(git_directory(directory), "config"), encoding="utf-8"
    ) as config:
        if not OWNED_REMOTE.search(config.read()):
            return None
    return os.path.relpath(os.path.realpath(path), directory)


def repository_has_tests(path):
    directory = os.path.dirname(os.path.realpath(path))
    while not os.path.isdir(directory):
        directory = os.path.dirname(directory)
    for revision in ("origin/HEAD", "origin/main", "HEAD"):
        listing = subprocess.run(
            [git_program(), "-C", directory, "ls-tree", "-r", "--full-tree", "--name-only", revision],
            capture_output=True,
            text=True,
        )
        if listing.returncode == 0:
            return EXISTING_TESTS.search(listing.stdout) is not None
    return False


def only_adds_tests(relative_path):
    if LINT_PATHS.search(relative_path) or WORKFLOW_PATHS.search(relative_path):
        return False
    return bool(
        TEST_PATHS.search(relative_path) or INLINE_TEST_PATHS.search(relative_path)
    )


def file_contents(path):
    if not os.path.isfile(path):
        return ""
    with open(path, encoding="utf-8", errors="replace") as existing:
        return existing.read()


def proposed_changes(hook_input):
    tool_input = hook_input.get("tool_input")
    patch = tool_input if isinstance(tool_input, str) else None
    if isinstance(tool_input, dict) and hook_input.get("tool_name") == "apply_patch":
        patch = str(tool_input.get("input") or tool_input.get("command") or "")
    if patch is not None:
        working_directory = hook_input.get("cwd") or os.getcwd()
        for _operation, path, body in PATCH_SECTION.findall(patch):
            lines = body.splitlines()
            removed = "\n".join(line[1:] for line in lines if line.startswith("-"))
            added = "\n".join(line[1:] for line in lines if line.startswith("+"))
            yield os.path.join(working_directory, path.strip()), removed, added
        return
    for path in collect_changed_file_paths(hook_input):
        if "content" in tool_input:
            yield path, file_contents(path), str(tool_input["content"])
            continue
        edits = tool_input.get("edits") or [tool_input]
        yield (
            path,
            "\n".join(str(edit.get("old_string") or "") for edit in edits),
            "\n".join(
                str(edit.get("new_string") or edit.get("new_source") or "")
                for edit in edits
            ),
        )


def adds_a_check(relative_path, previous, proposed):
    if TEST_PATHS.search(relative_path) or LINT_PATHS.search(relative_path):
        return True
    if WORKFLOW_PATHS.search(relative_path) and CHECK_WORKFLOW_NAMES.search(
        os.path.basename(relative_path)
    ):
        return True
    return any(
        path_pattern.search(relative_path)
        and len(list(content.finditer(proposed)))
        > len(list(content.finditer(previous)))
        for path_pattern, content in CHECK_CONTENT_BY_PATH
    )


def handle(hook_input):
    if hook_input.get("tool_name") not in {
        "Write",
        "Edit",
        "MultiEdit",
        "NotebookEdit",
        "apply_patch",
    }:
        return None
    for path, previous, proposed in proposed_changes(hook_input):
        try:
            relative_path = owned_repository_relative_path(path)
        except OSError:
            continue
        if relative_path and adds_a_check(relative_path, previous, proposed):
            if only_adds_tests(relative_path) and repository_has_tests(path):
                continue
            message = DENIAL.format(path=path)
            return HandlerResult(
                decision="deny", reason=message, system_message=f"BLOCKED: {message}"
            )
    return None
