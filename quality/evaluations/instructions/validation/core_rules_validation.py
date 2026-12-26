from instructions.instruction_format_diagnostics import InstructionFormatViolation

MAXIMUM_CORE_RULES_BYTES = 6300
MECHANICS_OWNED_BY_ANOTHER_SURFACE = (
    ".dotfiles",
    "heartbeat.md",
    "nixos",
    "`nix",
    "webfetch",
    "gh run",
    "claudex",
    "claude code",
    "codex",
    "opencode",
    "herdr",
    "a2a ",
    "/compact",
    "--resume",
    "rebuild",
    "python 3.12",
)
RETIRED_AUTHORITY = (
    "### judgment",
    "### ownership",
    "### skills",
    "<mandatory-skill-routes>",
    "let it own the domain-specific policy",
    "keep the full policy in that skill",
)
REQUIRED_SECTIONS = (
    "### Evidence",
    "### Autonomy",
    "### Completion",
    "### Delegation",
    "### Context",
    "### Coding",
    "### Instruction placement",
)


def validate_core_rules(path, add):
    core_rules = path.read_text(encoding="utf-8")
    problems = (
        _shape_problems(core_rules)
        + _fragment_problems(core_rules.lower())
        + _missing_section_problems(core_rules)
    )
    for problem in problems:
        add(path, InstructionFormatViolation("core_rules", None, problem))


def _shape_problems(core_rules):
    problems = []
    size = len(core_rules.encode())
    if size > MAXIMUM_CORE_RULES_BYTES:
        problems.append(
            f"{size} bytes is over the {MAXIMUM_CORE_RULES_BYTES} every session can "
            "afford; move mechanics to the surface that owns them"
        )
    if core_rules.startswith("---\n"):
        problems.append("core rules carry no frontmatter")
    return problems


def _fragment_problems(lowered_core_rules):
    reason_by_fragment = {
        **dict.fromkeys(
            MECHANICS_OWNED_BY_ANOTHER_SURFACE, "belongs to the surface that owns it"
        ),
        **dict.fromkeys(RETIRED_AUTHORITY, "was retired from the core rules"),
    }
    return [
        f"'{fragment}' {reason}"
        for fragment, reason in reason_by_fragment.items()
        if fragment in lowered_core_rules
    ]


def _missing_section_problems(core_rules):
    return [
        f"section '{section}' is missing"
        for section in REQUIRED_SECTIONS
        if section not in core_rules
    ]
