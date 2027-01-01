from __future__ import annotations

import re

from hook_dispatch import HandlerResult
from interactive_session_detection import (
    is_keyboard_driven_interactive_session,
)

SUBAGENT_SPAWN_TOOL_NAME = "Agent"
FORK_AGENT_TYPE = "fork"
CHEAP_MODEL_TIERS = frozenset({"haiku", "sonnet"})
MODEL_WHEN_NONE_IS_NAMED = "sonnet"
CHEAP_PINNED_AGENT_TYPES = frozenset(
    {
        "dotfiles:explore",
        "dotfiles:software-engineer",
    }
)
MODEL_NAME_SEPARATOR = re.compile(r"[^a-z]+")


def names_a_cheap_model(model_name):
    name_words = set(MODEL_NAME_SEPARATOR.split(model_name.lower()))
    return not name_words.isdisjoint(CHEAP_MODEL_TIERS)


def is_a_cheap_pinned_agent_type(subagent_type):
    return subagent_type in CHEAP_PINNED_AGENT_TYPES


def build_top_tier_model_message(requested_model):
    return (
        f"BLOCKED: this spawn asks for model '{requested_model}', but every subagent runs on haiku or "
        f"sonnet. Delegated work is mechanical by definition, and a top-tier subagent re-reads its whole "
        f"context at top-tier price on every turn. Re-attempt with model 'haiku' for search, run and "
        f"report work or 'sonnet' for implementation. Work that needs the top tier belongs in this "
        f"session, not in a subagent."
    )


def build_fork_message():
    return (
        "BLOCKED: a fork inherits this session's full context and always runs on this session's model, "
        "so no model setting can make it cheap. Spawn a pinned type or pass haiku or sonnet with a "
        "self-contained prompt instead, or do the work in this session."
    )


def text_field(tool_input, field_name):
    return (tool_input.get(field_name, "") or "").strip()


def fork_denial(subagent_type, requested_model):
    if subagent_type == FORK_AGENT_TYPE:
        return build_fork_message()
    return None


def top_tier_model_denial(subagent_type, requested_model):
    if requested_model and not names_a_cheap_model(requested_model):
        return build_top_tier_model_message(requested_model)
    return None


def leaves_the_model_open(subagent_type, requested_model):
    return not requested_model and not is_a_cheap_pinned_agent_type(subagent_type)


SPAWN_POLICY_RULES = (fork_denial, top_tier_model_denial)


def first_denial(subagent_type, requested_model):
    for rule in SPAWN_POLICY_RULES:
        denial = rule(subagent_type, requested_model)
        if denial:
            return denial
    return None


def is_a_governed_spawn(hook_input):
    return (
        hook_input.get("tool_name", "") == SUBAGENT_SPAWN_TOOL_NAME
        and is_keyboard_driven_interactive_session()
    )


def spawn_with_a_model(tool_input):
    return HandlerResult(
        decision="allow",
        updated_input={**tool_input, "model": MODEL_WHEN_NONE_IS_NAMED},
        additional_context=(
            f"This Agent call named no model, so it runs on "
            f"{MODEL_WHEN_NONE_IS_NAMED}. Name 'haiku' for search, run and report work."
        ),
    )


def handle(hook_input):
    if not is_a_governed_spawn(hook_input):
        return None
    tool_input = hook_input.get("tool_input") or {}
    subagent_type = text_field(tool_input, "subagent_type")
    requested_model = text_field(tool_input, "model")
    denial_message = first_denial(subagent_type, requested_model)
    if denial_message:
        return HandlerResult(
            decision="deny", reason=denial_message, system_message=denial_message
        )
    if leaves_the_model_open(subagent_type, requested_model):
        return spawn_with_a_model(tool_input)
    return None
