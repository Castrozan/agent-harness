import _imp
import atexit
import gc
import io
import os
import sys
from importlib.machinery import ModuleSpec, SourceFileLoader

import last_built_hook_modules

LIVE_ROOT_DIRECTORIES = last_built_hook_modules.LIVE_ROOT_DIRECTORIES
LIVE_LOCATIONS = last_built_hook_modules.LIVE_LOCATIONS
GARBAGE_COLLECTION_THRESHOLD = 50_000
LAST_BUILT_PREFIX = "last_built_hook_modules."
WARM_SERVER_MODULE = "warm_hook_server"


class BrokenLiveHookModule(ImportError):
    pass


class LiveHookModuleLoader(SourceFileLoader):
    def exec_module(self, module):
        try:
            super().exec_module(module)
        except BrokenLiveHookModule:
            raise
        except BaseException as error:
            raise BrokenLiveHookModule(
                f"{type(error).__name__}: {error}", name=self.name, path=self.path
            ) from error


class LiveHookModuleFinder:
    @staticmethod
    def find_spec(name, path=None, target=None):
        location = LIVE_LOCATIONS.get(name)
        if location is None or not os.path.isfile(location):
            return None
        return live_module_spec(name, location)


class RelocatedLiveHookModuleFinder:
    @staticmethod
    def find_spec(name, path=None, target=None):
        if "." in name or name in sys.stdlib_module_names:
            return None
        for root_directory in LIVE_ROOT_DIRECTORIES:
            for directory, child_directories, filenames in os.walk(root_directory):
                child_directories[:] = [
                    child_directory
                    for child_directory in child_directories
                    if child_directory not in ("__pycache__", "__tests__")
                ]
                if f"{name}.py" in filenames:
                    return live_module_spec(name, os.path.join(directory, f"{name}.py"))
        if name in LIVE_LOCATIONS:
            raise BrokenLiveHookModule(
                "file is missing", name=name, path=LIVE_LOCATIONS[name]
            )
        return None


def live_module_spec(name, location):
    module_spec = ModuleSpec(name, LiveHookModuleLoader(name, location), origin=location)
    module_spec.has_location = True
    return module_spec


class LastBuiltHookModuleLoader:
    @staticmethod
    def find_spec(name, path=None, target=None):
        if name in LIVE_LOCATIONS:
            return ModuleSpec(name, LastBuiltHookModuleLoader)
        return None

    @staticmethod
    def create_module(module_spec):
        return None

    @staticmethod
    def get_code(name):
        return _imp.get_frozen_object(LAST_BUILT_PREFIX + name)

    @staticmethod
    def is_package(name):
        return False

    @staticmethod
    def exec_module(module):
        exec(LastBuiltHookModuleLoader.get_code(module.__name__), module.__dict__)


class ReplayableInput:
    def __init__(self, stream):
        self.stream = stream
        self.text = None

    def read(self):
        if self.text is None:
            self.text = self.stream.read()
        return self.text

    def __getattr__(self, name):
        return getattr(self.stream, name)


def run_as_main(name, finder):
    main_module = sys.modules["__main__"]
    main_namespace = main_module.__dict__
    main_namespace.clear()
    main_namespace.update(__name__="__main__", __builtins__=__builtins__)
    module_spec = finder.find_spec(name) or RelocatedLiveHookModuleFinder.find_spec(
        name
    )
    if module_spec is None:
        raise ModuleNotFoundError(f"No hook module named {name!r}", name=name)
    if module_spec.origin:
        main_namespace["__file__"] = module_spec.origin
    exec(module_spec.loader.get_code(name), main_namespace)
    if name.endswith("-dispatcher"):
        raise BrokenLiveHookModule(
            "dispatcher ended without a decision", name=name, path=module_spec.origin
        )


def live_file_blamed_for(error):
    while error is not None:
        if isinstance(error, SyntaxError) and error.filename:
            return error.filename
        if names_its_own_broken_file(error):
            return error.path
        blamed_file = innermost_live_file(error.__traceback__)
        if error.__cause__ is None:
            return blamed_file
        error = error.__cause__


def names_its_own_broken_file(error):
    return (
        isinstance(error, ImportError)
        and error.path
        and error.__cause__ is None
        and error.name_from is None
    )


def innermost_live_file(traceback):
    blamed_file = None
    while traceback is not None:
        filename = traceback.tb_frame.f_code.co_filename
        if filename.startswith(LIVE_ROOT_DIRECTORIES):
            blamed_file = filename
        traceback = traceback.tb_next
    return blamed_file


def report_broken_live_module(name, error):
    broken_file = live_file_blamed_for(error) or LIVE_LOCATIONS.get(name, name)
    summary = " ".join(str(error).split())
    print(
        f"run-hook: {broken_file} is broken ({type(error).__name__}: {summary}); "
        f"ran the last built hooks for {name}",
        file=sys.stderr,
    )


def release_held_output(held_output, standard_output):
    sys.stdout = standard_output
    standard_output.write(held_output.getvalue())


def run_hook_module(name, standard_modules):
    arguments = list(sys.argv)
    replayable_input = sys.stdin = ReplayableInput(sys.stdin)
    standard_output = sys.stdout
    sys.meta_path.insert(0, LiveHookModuleFinder)
    sys.meta_path.append(RelocatedLiveHookModuleFinder)
    held_output = sys.stdout = io.StringIO()
    try:
        run_as_main(name, LiveHookModuleFinder)
        release_held_output(held_output, standard_output)
        return
    except SystemExit:
        release_held_output(held_output, standard_output)
        raise
    except BaseException as error:
        if name not in LIVE_LOCATIONS:
            release_held_output(held_output, standard_output)
            raise
        report_broken_live_module(name, error)
    sys.argv[:] = arguments
    sys.stdin = replayable_input
    sys.stdout = standard_output
    sys.meta_path.remove(LiveHookModuleFinder)
    sys.meta_path.remove(RelocatedLiveHookModuleFinder)
    for module_name in set(sys.modules) - standard_modules:
        if module_name in LIVE_LOCATIONS:
            del sys.modules[module_name]
    sys.meta_path.insert(0, LastBuiltHookModuleLoader)
    run_as_main(name, LastBuiltHookModuleLoader)


def exit_status_of(system_exit):
    if system_exit.code is None:
        return 0
    if isinstance(system_exit.code, int):
        return system_exit.code & 0xFF
    print(system_exit.code, file=sys.stderr)
    return 1


def run_to_exit_status(name, standard_modules):
    exit_status = 0
    try:
        run_hook_module(name, standard_modules)
    except SystemExit as system_exit:
        exit_status = exit_status_of(system_exit)
    except BaseException:
        sys.excepthook(*sys.exc_info())
        exit_status = 1
    if "threading" in sys.modules:
        sys.modules["threading"]._shutdown()
    atexit._run_exitfuncs()
    return exit_status


def leave_process(exit_status):
    try:
        sys.stdout.flush()
        sys.stderr.flush()
    except OSError:
        exit_status = exit_status or 120
    os._exit(exit_status)


def main():
    gc.set_threshold(GARBAGE_COLLECTION_THRESHOLD)
    if sys.argv[0] == WARM_SERVER_MODULE:
        import warm_hook_server

        warm_hook_server.main(sys.argv[1:])
        return
    leave_process(run_to_exit_status(sys.argv[0], set(sys.modules)))
