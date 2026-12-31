import _imp
import ast
import importlib
import marshal
import os
import sys
from pathlib import Path

LAST_BUILT_PREFIX = "last_built_hook_modules"
RUNNER_MODULES = {
    "re": "cached_regular_expressions.py",
    "hook_module_launcher": "hook_module_launcher.py",
    "warm_hook_server": "warm_hook_server.py",
}
MODULES_LOADED_ON_DEMAND = ("runpy", "shutil", "subprocess", "concurrent.futures.thread")


def leading_statement_count(module_body):
    count = 0
    if (
        module_body
        and isinstance(module_body[0], ast.Expr)
        and isinstance(module_body[0].value, ast.Constant)
    ):
        count = 1
    while (
        count < len(module_body)
        and isinstance(module_body[count], ast.ImportFrom)
        and module_body[count].module == "__future__"
    ):
        count += 1
    return count


def bytecode_with_source_location(source_path, is_package):
    tree = ast.parse(source_path.read_bytes(), filename=str(source_path))
    location = f"__file__ = {str(source_path)!r}\n"
    if is_package:
        location += f"__path__ = [{str(source_path.parent)!r}]\n"
    insertion_index = leading_statement_count(tree.body)
    tree.body[insertion_index:insertion_index] = ast.parse(location).body
    return compile(tree, str(source_path), "exec", dont_inherit=True)


def import_every_hook_module(hook_directory):
    for source_path in sorted(hook_directory.glob("*.py")):
        importlib.import_module(source_path.stem)
    for module_name in MODULES_LOADED_ON_DEMAND:
        importlib.import_module(module_name)


def embeddable_modules(live_module_names):
    for name, module in sorted(sys.modules.items()):
        specification = getattr(module, "__spec__", None)
        if specification is None or specification.name != name or _imp.is_frozen(name):
            continue
        if not (specification.origin or "").endswith(".py") or name in RUNNER_MODULES:
            continue
        source_path = Path(specification.origin)
        is_package = specification.submodule_search_locations is not None
        embedded_name = name
        if name in live_module_names:
            embedded_name = f"{LAST_BUILT_PREFIX}.{name}"
        yield (
            embedded_name,
            bytecode_with_source_location(source_path, is_package),
            is_package,
        )


def live_locations(live_root_directories):
    return {
        source_path.stem: live_directory + str(source_path)[len(source_directory) :]
        for source_directory, live_directory in live_root_directories
        for source_path in Path(source_directory).rglob("*.py")
        if not {"__pycache__", "__tests__"} & set(source_path.parts)
    }


def runner_modules(runner_directory, live_root_directories):
    for name, filename in RUNNER_MODULES.items():
        source = (runner_directory / filename).read_text()
        yield name, compile(source, f"<{name}>", "exec", dont_inherit=True), name == "re"
    live_catalog = (
        f"LIVE_ROOT_DIRECTORIES = {tuple(live for _, live in live_root_directories)!r}\n"
        f"LIVE_LOCATIONS = {live_locations(live_root_directories)!r}\n"
    )
    yield LAST_BUILT_PREFIX, compile(live_catalog, LAST_BUILT_PREFIX, "exec"), True


def write_frozen_module_table(modules, output_path):
    byte_arrays = []
    table_entries = []
    for index, (name, code, is_package) in enumerate(modules):
        byte_arrays.append(
            f"static const unsigned char module_{index}[] = "
            f"{{{','.join(map(str, marshal.dumps(code)))}}};"
        )
        table_entries.append(
            f'    {{"{name}", module_{index}, sizeof(module_{index}), {int(is_package)}}},'
        )
    output_path.write_text(
        "\n".join(
            [
                "#include <Python.h>",
                *byte_arrays,
                "const struct _frozen embedded_python_modules[] = {",
                *table_entries,
                "    {0},",
                "};",
                "",
            ]
        )
    )


def main():
    hook_directory, site_packages, output_path = map(Path, sys.argv[1:4])
    live_root_directories = [
        tuple(live_root.split("=", 1)) for live_root in sys.argv[4:]
    ]
    runner_directory = Path(os.path.realpath(__file__)).parent
    sys.path[:0] = [
        str(hook_directory),
        *(source_directory for source_directory, _ in live_root_directories),
        str(site_packages),
    ]
    sys.argv = [sys.argv[0]]
    import_every_hook_module(hook_directory)
    write_frozen_module_table(
        [
            *runner_modules(runner_directory, live_root_directories),
            *embeddable_modules(live_locations(live_root_directories)),
        ],
        output_path,
    )


if __name__ == "__main__":
    main()
