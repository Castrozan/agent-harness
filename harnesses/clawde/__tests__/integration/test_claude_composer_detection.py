import pytest
from hypothesis import given, strategies as st

from a2a_test_client import request_json


PLAIN_BORDER = "─" * 80
GREY_BORDER = "\x1b[0m\x1b[38;2;136;136;136m" + "─" * 80 + "\x1b[0m"
NAMED_BORDER = "─" * 121 + " silver-voice-adapter-probe ─"
WIDE_BORDER = "─" * 150


@pytest.mark.parametrize(
    "before,inside,after,empty",
    [
        (GREY_BORDER, "❯\u00a0", GREY_BORDER + "\nfooter", True),
        (
            GREY_BORDER,
            "❯\u00a0\x1b[0m\x1b[2mrebuild once the toplevel finishes\x1b[0m",
            GREY_BORDER + "\nfooter",
            True,
        ),
        (
            NAMED_BORDER,
            '❯\u00a0\x1b[2mTry "create a util logging.py that..."\x1b[0m',
            WIDE_BORDER,
            True,
        ),
        *(
            (border, inside, closing, False)
            for border, closing in (
                (PLAIN_BORDER, PLAIN_BORDER),
                (NAMED_BORDER, WIDE_BORDER),
            )
            for inside in (
                "❯ unfinished",
                "❯ \ncontinued",
                "[Image #1]\n❯ ",
                "❯ \n[Image #1]",
            )
        ),
        *(
            (PLAIN_BORDER, prompt, PLAIN_BORDER, False)
            for prompt in (
                "❯ \x1b[2mcon\x1b[0mtinue",
                "❯ typed\x1b[2m suggestion\x1b[0m",
                "❯ \x1b[2mcontinue\x1b[22m now",
                "❯ \x1b[38;2;153;153;153mcontinue\x1b[0m",
            )
        ),
    ],
)
def test_claude_composer_is_empty_only_when_bordered_and_blank_or_wholly_dim(
    transport_package, before, inside, after, empty
):
    capture = f"{before}\n{inside}\n{after}"
    assert (
        bool(
            transport_package.prompt_adapter.composer_is_observably_empty(
                capture, "claude"
            )
        )
        is empty
    )


@pytest.mark.parametrize("draft,expected_status", [("", 201), ("half typed", 502)])
def test_a_claude_prompt_suggestion_never_blocks_peer_work_but_a_human_draft_does(
    owned_fleet, draft, expected_status
):
    target = owned_fleet.target
    target.harness = "claude"
    target.suggestion = "rebuild once the toplevel finishes"
    target.draft = draft
    response_status, task = request_json(
        owned_fleet, "POST", "/agents/owned-peer/tasks/send", {"input": "peer work"}
    )
    assert response_status == expected_status
    if draft:
        assert "composer_occupied" in task["errorMessage"]
        assert target.draft == draft
        assert not target.submitted
    else:
        assert task["state"] == "working"
        assert target.submitted == ["peer work"]


@given(
    st.text(
        alphabet=st.characters(whitelist_categories=("L", "N", "P")),
        min_size=1,
        max_size=80,
    )
)
def test_named_claude_borders_keep_arbitrary_session_labels_outside_the_composer(
    transport_package, label
):
    border = "─" * 80
    for content, empty in (("\x1b[2msuggestion\x1b[0m", True), ("human draft", False)):
        capture = f"{border} {label} ─\n❯ {content}\n{border}"
        assert (
            bool(
                transport_package.prompt_adapter.composer_is_observably_empty(
                    capture, "claude"
                )
            )
            is empty
        )
