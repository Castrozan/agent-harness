import fcntl
import gc
import importlib
import io
import os
import re
import resource
import selectors
import signal
import socket
import struct
import sys
import threading
import time

import hook_module_launcher as launcher

ACKNOWLEDGEMENT = b"\1"
IDLE_SECONDS = 1800
PENDING_CONNECTIONS = 128
READ_BYTES = 1 << 20
REQUEST_HEADER = struct.Struct("7q")
REPLY_HEADER = struct.Struct("III")
MODULES_LOADED_ON_DEMAND = (
    "hashlib",
    "json",
    "pathlib",
    "shutil",
    "subprocess",
    "tempfile",
    "unicodedata",
)
VARIABLES_READ_WHILE_LOADING = (
    "HOME",
    "XDG_CACHE_HOME",
    "XDG_CONFIG_HOME",
    "XDG_STATE_HOME",
)
TOOL_VARIABLES = (
    "DOTFILES_CODE_SHAPE_AST_GREP",
    "DOTFILES_CODE_SHAPE_BIOME",
    "DOTFILES_CODE_SHAPE_RUFF",
    "DOTFILES_HOOK_RUNNER",
    "DOTFILES_WELLPUT_HOOK",
)


class WarmHookServer:
    def __init__(self, socket_path, lock, listener_descriptor):
        self.lock = lock
        self.socket_path = socket_path
        self.standard_modules = set(sys.modules)
        self.loading_environment = _loading_environment(os.environ)
        self.tool_paths = {name: os.environ[name] for name in TOOL_VARIABLES}
        self.live_paths = _live_paths()
        self.live_files = self._live_file_states()
        _load_every_live_module()
        self.known_patterns = None
        self._learn_patterns()
        if self._live_file_states() != self.live_files:
            raise RuntimeError("the hooks changed while they were loading")
        self.listener = _listener(socket_path, listener_descriptor)
        self.selector = selectors.DefaultSelector()

    def serve(self):
        self.wakeup = wakeup_reader, wakeup_writer = os.pipe()
        os.set_blocking(wakeup_reader, False)
        os.set_blocking(wakeup_writer, False)
        signal.signal(signal.SIGCHLD, lambda *_: None)
        signal.set_wakeup_fd(wakeup_writer, warn_on_full_buffer=False)
        self.selector.register(self.listener, selectors.EVENT_READ)
        self.selector.register(wakeup_reader, selectors.EVENT_READ)
        gc.collect()
        gc.freeze()
        while True:
            ready = self.selector.select(IDLE_SECONDS)
            if not ready:
                for suffix in ("", ".started", ".lock"):
                    os.unlink(self.socket_path + suffix)
                return
            for key, _ in ready:
                if key.fileobj is self.listener:
                    self._accept()
                else:
                    os.read(wakeup_reader, READ_BYTES)
                    _collect_finished_children()
                    self._learn_patterns()

    def _live_file_states(self):
        return [_file_state(path) for path in self.live_paths]

    def _learn_patterns(self):
        known_patterns = _file_state(re.program_cache_path())
        if known_patterns == self.known_patterns:
            return
        self.known_patterns = known_patterns
        re.programs_by_pattern = re.load_program_cache()
        for (pattern, flags), program in re.programs_by_pattern.items():
            if (pattern, flags) not in re.patterns_in_process:
                re.patterns_in_process[pattern, flags] = re.pattern_from_program(
                    pattern, program
                )

    def _accept(self):
        connection, _ = self.listener.accept()
        if self._live_file_states() != self.live_files:
            connection.close()
            self._load_again()
        if not _sees_the_same_files(connection):
            connection.close()
            return
        try:
            connection.send(ACKNOWLEDGEMENT)
        except OSError:
            connection.close()
            return
        if os.fork() == 0:
            self._answer(connection)
        connection.close()

    def _load_again(self):
        os.set_inheritable(self.listener.fileno(), True)
        os.set_inheritable(self.lock, True)
        runner = os.path.join(
            os.path.dirname(self.tool_paths["DOTFILES_HOOK_RUNNER"]), "hook-runner"
        )
        os.execv(
            runner,
            [
                runner,
                "warm_hook_server",
                self.socket_path,
                str(self.lock),
                str(self.listener.fileno()),
            ],
        )

    def _answer(self, connection):
        try:
            signal.set_wakeup_fd(-1)
            signal.signal(signal.SIGCHLD, signal.SIG_DFL)
            self.listener.close()
            self.selector.close()
            for descriptor in (self.lock, *self.wakeup):
                os.close(descriptor)
            request = _read_request(connection)
            threading.Thread(
                target=_exit_when_the_client_leaves, args=(connection,), daemon=True
            ).start()
            reply = self._reply_to(request)
            if reply is not None:
                connection.sendall(reply)
                connection.shutdown(socket.SHUT_WR)
        finally:
            os._exit(0)

    def _reply_to(self, request):
        directory, arguments, environment, hook_input, limits = request
        if _loading_environment(environment) != self.loading_environment:
            return None
        os.chdir(directory)
        os.environ.clear()
        os.environ.update(environment)
        os.environ.update(self.tool_paths)
        time.tzset()
        _take_limits(*limits)
        sys.argv = arguments
        sys.stdin = _text_stream(hook_input)
        output = sys.stdout = _text_stream()
        errors = sys.stderr = _text_stream()
        exit_status = launcher.run_to_exit_status(arguments[0], self.standard_modules)
        output.flush()
        errors.flush()
        output_bytes = output.buffer.getvalue()
        error_bytes = errors.buffer.getvalue()
        return (
            REPLY_HEADER.pack(exit_status, len(output_bytes), len(error_bytes))
            + output_bytes
            + error_bytes
        )


def _take_limits(file_mask, priority, *open_files):
    os.umask(file_mask)
    if os.getpriority(os.PRIO_PROCESS, 0) != priority:
        os.setpriority(os.PRIO_PROCESS, 0, priority)
    if resource.getrlimit(resource.RLIMIT_NOFILE) != tuple(open_files):
        resource.setrlimit(resource.RLIMIT_NOFILE, open_files)


def _collect_finished_children():
    try:
        while os.waitpid(-1, os.WNOHANG)[0]:
            pass
    except ChildProcessError:
        pass


def _exit_when_the_client_leaves(connection):
    try:
        connection.recv(1)
    finally:
        os._exit(1)


def _loading_environment(environment):
    return [environment.get(name) for name in VARIABLES_READ_WHILE_LOADING]


def _live_paths():
    paths = []
    for root_directory in launcher.LIVE_ROOT_DIRECTORIES:
        for directory, child_directories, filenames in os.walk(root_directory):
            child_directories[:] = [
                child
                for child in child_directories
                if child not in ("__pycache__", "__tests__")
            ]
            paths.append(directory)
            paths += [os.path.join(directory, filename) for filename in filenames]
    return paths


def _file_state(path):
    try:
        status = os.stat(path)
    except OSError:
        return None
    return status.st_ino, status.st_size, status.st_mtime_ns


def _load_every_live_module():
    sys.meta_path.insert(0, launcher.LiveHookModuleFinder)
    sys.meta_path.append(launcher.RelocatedLiveHookModuleFinder)
    for name in (*MODULES_LOADED_ON_DEMAND, *launcher.LIVE_LOCATIONS):
        importlib.import_module(name)
    sys.meta_path.remove(launcher.LiveHookModuleFinder)
    sys.meta_path.remove(launcher.RelocatedLiveHookModuleFinder)


def _listener(socket_path, descriptor):
    if descriptor is not None:
        listener = socket.socket(fileno=descriptor)
        listener.set_inheritable(False)
        return listener
    if os.path.lexists(socket_path):
        os.unlink(socket_path)
    listener = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    listener.bind(socket_path)
    os.chmod(socket_path, 0o600)
    listener.listen(PENDING_CONNECTIONS)
    return listener


def _sees_the_same_files(connection):
    if sys.platform != "linux":
        return True
    credentials = connection.getsockopt(
        socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")
    )
    client = struct.unpack("3i", credentials)[0]
    try:
        return os.readlink(f"/proc/{client}/ns/mnt") == os.readlink("/proc/self/ns/mnt")
    except OSError:
        return False


def _read_request(connection):
    header = _read_exactly(connection, REQUEST_HEADER.size)
    context_length, input_length, argument_count, *limits = REQUEST_HEADER.unpack(
        header
    )
    context = _read_exactly(connection, context_length)
    hook_input = _read_exactly(connection, input_length)
    directory, *fields = os.fsdecode(context).removesuffix("\0").split("\0")
    environment = {}
    for variable in fields[argument_count:]:
        name, separator, value = variable.partition("=")
        if name and separator:
            environment[name] = value
    return directory, fields[:argument_count], environment, hook_input, limits


def _read_exactly(connection, length):
    received = bytearray()
    while len(received) < length:
        chunk = connection.recv(min(length - len(received), READ_BYTES))
        if not chunk:
            raise EOFError("the hook client left")
        received += chunk
    return bytes(received)


def _text_stream(contents=b""):
    return io.TextIOWrapper(
        io.BytesIO(contents), encoding="utf-8", errors="surrogateescape", newline="\n"
    )


def _start_lock(socket_path):
    lock = os.open(f"{socket_path}.lock", os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return None
    return lock


def main(arguments):
    socket_path, *descriptors = arguments
    if descriptors:
        lock, listener_descriptor = map(int, descriptors)
        os.set_inheritable(lock, False)
    else:
        lock, listener_descriptor = _start_lock(socket_path), None
        if lock is None:
            return
    try:
        server = WarmHookServer(socket_path, lock, listener_descriptor)
    except BaseException:
        if listener_descriptor is not None:
            os.unlink(socket_path)
        raise
    server.serve()
