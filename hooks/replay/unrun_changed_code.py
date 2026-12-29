import ast
import atexit
import os
import sys
from collections.abc import Iterator

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
RUNS_NOTHING = (*FUNCTIONS, ast.ClassDef, ast.Global, ast.Nonlocal, ast.Pass)
OWN_DIRECTORY = "hooks/replay/"


def changed_lines_by_path(changed_file: str) -> dict[str, set[int]]:
    lines_by_path: dict[str, set[int]] = {}
    with open(changed_file) as changed:
        for entry in changed:
            path, line = entry.rstrip("\n").split("\t")
            lines_by_path.setdefault(path, set()).add(int(line))
    return lines_by_path


def statements_by_function(
    node: ast.AST, function_name: str = "", scope: str = ""
) -> Iterator[tuple[str, ast.stmt]]:
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (*FUNCTIONS, ast.ClassDef)):
            name = f"{scope}{child.name}"
            inner = name if isinstance(child, FUNCTIONS) else ""
            yield from statements_by_function(child, inner, f"{name}.")
            continue
        if function_name and isinstance(child, ast.stmt):
            yield function_name, child
        yield from statements_by_function(child, function_name, scope)


def runs_nothing(statement: ast.stmt) -> bool:
    return isinstance(statement, RUNS_NOTHING) or (
        isinstance(statement, ast.Expr) and isinstance(statement.value, ast.Constant)
    )


def own_lines(statement: ast.stmt) -> range:
    nested = [
        child.lineno
        for child in ast.walk(statement)
        if isinstance(child, ast.stmt) and child is not statement
    ]
    last = min(nested) - 1 if nested else statement.end_lineno
    return range(statement.lineno, max(last, statement.lineno) + 1)


def changed_code(program_directory: str, changed_file: str) -> dict:
    names_by_place: dict[tuple[str, int], str] = {}
    for path, changed in changed_lines_by_path(changed_file).items():
        source = os.path.join(program_directory, path)
        if not path.endswith(".py") or path.startswith(OWN_DIRECTORY):
            continue
        with open(source) as program:
            tree = ast.parse(program.read())
        for function_name, statement in statements_by_function(tree):
            lines = own_lines(statement)
            if runs_nothing(statement) or changed.isdisjoint(lines):
                continue
            for line in lines:
                names_by_place[source, line] = f"{path} {function_name}"
    return names_by_place


def report_unrun_changed_code(program_directory: str) -> None:
    changed_file = os.environ.get("REPLAY_CHANGED")
    unrun_file = os.environ.get("REPLAY_UNRUN")
    if not changed_file or not unrun_file:
        return
    names_by_place = changed_code(program_directory, changed_file)
    unrun = dict.fromkeys(names_by_place.values())
    monitoring = sys.monitoring

    def line_ran(code, line: int):
        unrun.pop(names_by_place.get((code.co_filename, line)), None)
        return monitoring.DISABLE

    def write_unrun() -> None:
        with open(unrun_file, "w") as unrun_names:
            unrun_names.writelines(f"{name}\n" for name in unrun)

    if unrun:
        monitoring.use_tool_id(monitoring.COVERAGE_ID, "replay")
        monitoring.register_callback(
            monitoring.COVERAGE_ID, monitoring.events.LINE, line_ran
        )
        monitoring.set_events(monitoring.COVERAGE_ID, monitoring.events.LINE)
    atexit.register(write_unrun)
