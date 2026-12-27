#!/usr/bin/env python3

from __future__ import annotations

from datetime import datetime

from hook_dispatch import HandlerResult
from session_context_banner_formatter import (
    format_environment_section,
    format_git_section,
    format_project_context_section,
    format_system_info_section,
    format_time_sections,
)
from session_context_concurrent_gathering import start_gathering
from session_context_environment import check_environment
from session_context_git_status import get_git_status
from session_context_hyprland import (
    detect_hyprland_workspace_context,
    format_hyprland_workspace_section,
)
from session_context_project_context import check_project_context
from session_context_system_info import get_system_info


def handle(hook_input: dict):
    finish_gathering = start_gathering(
        {
            "git": get_git_status,
            "environment": check_environment,
            "hyprland": detect_hyprland_workspace_context,
            "project": check_project_context,
            "system": get_system_info,
        }
    )
    return lambda: session_context_result(finish_gathering())


def session_context_result(gathered: dict):
    sections = []
    for formatter, gathered_key in (
        (format_git_section, "git"),
        (format_environment_section, "environment"),
        (format_hyprland_workspace_section, "hyprland"),
        (format_project_context_section, "project"),
        (format_system_info_section, "system"),
    ):
        section = formatter(gathered[gathered_key])
        if section:
            sections.append(section)

    sections.extend(format_time_sections(datetime.now()))

    if not sections:
        return None
    return HandlerResult(additional_context="SESSION CONTEXT:\n" + "\n".join(sections))
