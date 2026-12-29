from command_runner import run_command_capturing_stdout
from process_table_parsers import command_first_token_basename, sum_process_cpu_percent


def collect_window_server_cpu() -> list:
    ps_output = run_command_capturing_stdout(["ps", "-Ao", "pcpu=,comm="])
    window_server_cpu_percent = sum_process_cpu_percent(
        ps_output,
        lambda command_text: command_first_token_basename(command_text)
        == "WindowServer",
    )
    return [
        {
            "metric": "window_server_cpu_percent",
            "value": window_server_cpu_percent,
            "labels": {},
        }
    ]


metric_collectors = [
    ("terminal.window_server_cpu", collect_window_server_cpu),
]
