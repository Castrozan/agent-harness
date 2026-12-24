import background_wait_shape_classifier as sut
import pytest

POLLING_PROGRAM = "import time\nwhile True:\n    time.sleep(5)\n"


@pytest.mark.parametrize(
    "command",
    [
        f"python3 - <<'EOF'\n{POLLING_PROGRAM}EOF",
        f"python3 <<'EOF'\n{POLLING_PROGRAM}EOF",
        f"python3 -c '{POLLING_PROGRAM}'",
    ],
)
def test_a_python_program_that_polls_by_sleeping_is_a_wait(command):
    assert sut.delay_wait_in(command).rule_name == "sleep-paced-loop"


@pytest.mark.parametrize(
    "command",
    [
        f"cat > poll.py <<'EOF'\n{POLLING_PROGRAM}EOF",
        f"python3 load.py <<'EOF'\n{POLLING_PROGRAM}EOF",
        "python3 - <<'EOF'\nimport time\nwhile frames():\n    time.sleep(0.02)\nEOF",
        f"cat > run.sh <<'EOF'\npython3 - <<'PY'\n{POLLING_PROGRAM}PY\nEOF",
    ],
)
def test_a_polling_program_only_written_or_pacing_frames_is_no_wait(command):
    assert sut.delay_wait_in(command) is None
