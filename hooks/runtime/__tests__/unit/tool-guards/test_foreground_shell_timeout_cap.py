import sys
from pathlib import Path

from hypothesis import given
from hypothesis import strategies as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from hook_module_loader import import_hyphenated_hook_module  # noqa: E402

foreground_shell_timeout_cap_handler = import_hyphenated_hook_module(
    "foreground_shell_timeout_cap_handler"
)
CEILING = foreground_shell_timeout_cap_handler.FOREGROUND_WAIT_CEILING_MILLISECONDS

shell_inputs = st.fixed_dictionaries(
    {"command": st.text(min_size=1)},
    optional={
        "timeout": st.integers(min_value=0, max_value=2 * 60 * 60 * 1000),
        "background": st.booleans(),
        "description": st.text(),
        "workdir": st.text(),
    },
)


def capped(tool_input):
    return foreground_shell_timeout_cap_handler.handle(
        {"tool_name": "Bash", "tool_input": tool_input}
    )


@given(shell_inputs)
def test_every_foreground_shell_call_waits_at_most_the_ceiling(tool_input):
    result = capped(tool_input)
    if tool_input.get("background") is True:
        assert result is None
        return
    effective_input = tool_input if result is None else result.updated_input
    assert 0 < effective_input.get("timeout", 0) <= CEILING
    assert {
        key: value for key, value in effective_input.items() if key != "timeout"
    } == {key: value for key, value in tool_input.items() if key != "timeout"}


def test_a_short_requested_wait_is_kept():
    assert capped({"command": "git status", "timeout": 2000}) is None
