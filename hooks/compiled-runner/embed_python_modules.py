import _imp
import ast
import importlib
import marshal
import sys
from pathlib import Path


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
    return marshal.dumps(compile(tree, str(source_path), "exec", dont_inherit=True))


def import_every_hook_module(hook_directory):
    for source_path in sorted(hook_directory.glob("*.py")):
        importlib.import_module(source_path.stem)


def embeddable_modules():
    for name, module in sorted(sys.modules.items()):
        specification = getattr(module, "__spec__", None)
        if specification is None or specification.name != name or _imp.is_frozen(name):
            continue
        if (specification.origin or "").endswith(".py"):
            yield (
                name,
                Path(specification.origin),
                specification.submodule_search_locations is not None,
            )


def write_frozen_module_table(output_path):
    byte_arrays = []
    table_entries = []
    for index, (name, source_path, is_package) in enumerate(embeddable_modules()):
        bytecode = bytecode_with_source_location(source_path, is_package)
        byte_arrays.append(
            f"static const unsigned char module_{index}[] = "
            f"{{{','.join(map(str, bytecode))}}};"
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
    hook_directory, site_packages, output_path = map(Path, sys.argv[1:])
    sys.path[:0] = [str(hook_directory), str(site_packages)]
    sys.argv = [sys.argv[0]]
    import_every_hook_module(hook_directory)
    write_frozen_module_table(output_path)


if __name__ == "__main__":
    main()
