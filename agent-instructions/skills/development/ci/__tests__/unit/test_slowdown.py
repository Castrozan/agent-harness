from ci_watcher.slowdown import slower_jobs


def run_taking(minutes, conclusion="success"):
    return [
        {
            "name": "tests",
            "conclusion": conclusion,
            "started_at": "2026-01-01T10:00:00Z",
            "completed_at": f"2026-01-01T10:{minutes:02}:00Z",
        }
    ]


def test_a_job_taking_twice_its_median_is_named_with_both_times():
    usual_runs = [run_taking(minutes) for minutes in (9, 10, 10, 11, 40)]
    assert slower_jobs(run_taking(20), usual_runs) == ["tests: 20.0 min, usually 10.0"]
    assert slower_jobs(run_taking(19), usual_runs) == []
    assert slower_jobs(run_taking(20, "failure"), usual_runs) == []
    assert slower_jobs(run_taking(20), usual_runs[1:]) == []
    assert slower_jobs(run_taking(2), [run_taking(1)] * 5) == []
