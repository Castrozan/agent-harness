import argparse

import pytest
from command_line import result_count
from hypothesis import given
from hypothesis import strategies as st


@given(st.integers())
def test_a_result_count_is_accepted_only_from_one_upward(number):
    if number >= 1:
        assert result_count(str(number)) == number
        return
    with pytest.raises(argparse.ArgumentTypeError):
        result_count(str(number))
