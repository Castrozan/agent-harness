import sys

from claude_pxpipe_harness import SCRIPTS_DIRECTORY
from hypothesis import given
from hypothesis import strategies as st

sys.path.insert(0, str(SCRIPTS_DIRECTORY))
import claude_pxpipe as LAUNCHER

MODEL_OPTION_SPELLINGS = st.sampled_from(["--model", "--model=anything"])
ARGUMENTS_WITHOUT_MODEL_OPTION = st.lists(
    st.text().filter(lambda argument: not argument.startswith("--model"))
)


@given(arguments=ARGUMENTS_WITHOUT_MODEL_OPTION)
def test_the_default_model_leads_arguments_that_name_no_model(arguments):
    assert LAUNCHER.with_default_model(arguments) == [
        "--model",
        "claude-opus-5-6",
        *arguments,
    ]


@given(
    arguments=ARGUMENTS_WITHOUT_MODEL_OPTION,
    model_option=MODEL_OPTION_SPELLINGS,
    position=st.integers(min_value=0),
)
def test_arguments_that_name_a_model_are_left_unchanged(
    arguments, model_option, position
):
    with_model_option = list(arguments)
    with_model_option.insert(position % (len(arguments) + 1), model_option)

    assert LAUNCHER.with_default_model(with_model_option) == with_model_option
