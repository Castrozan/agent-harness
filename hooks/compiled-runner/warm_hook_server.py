import fcntl
import gc
import importlib
import io
import os
import selectors
import signal
import socket
import struct
import sys

import hook_module_launcher as launcher

ACKNOWLEDGEMENT = b"\1"
IDLE_SECONDS = 1800
PENDING_CONNECTIONS = 128
READ_BYTES = 1 << 20
REQUEST_HEADER = struct.Struct("II")
REPLY_HEADER = struct.Struct("III")
MODULES_LOADED_ON_DEMAND = (
    "hashlib",
    "json",
    "pathlib",
    "shutil",
    "subprocess",
    "tempfile",
    "threading",
    "unicodedata",
)
VARIABLES_READ_WHILE_LOADING = (
    "HOME",
    "XDG_CACHE_HOME",
    "XDG_CONFIG_HOME",
    "XDG_STATE_HOME",
)
TOOL_VARIABLE_PREFIX = "DOTFILES_"


class WarmHookServer:
    def __init__(self, socket_path, listener_descriptor):
        self.socket_path = socket_path
        self.standard_modules = set(sys.modules)
        self.loading_environment = _loading_environment(os.environ)
        self.tool_paths = {
            name: value
            for name, value in os.environ.items()
            if name.startswith(TOOL_VARIABLE_PREFIX)
        }
        self.live_files = _live_files()
        _load_every_live_module()
        if _live_files() != self.live_files:
            raise RuntimeError("the hooks changed while they were loading")
        self.listener = _listener(socket_path, listener_descriptor)
        self.selector = selectors.DefaultSelector()
        self.connections_by_child = {}

    def serve(self):
        wakeup_reader, wakeup_writer = os.pipe()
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
            if not ready and not self.connections_by_child:
                os.unlink(self.socket_path)
                return
            for key, _ in ready:
                if key.fileobj is self.listener:
                    self._accept()
                elif key.fileobj == wakeup_reader:
                    os.read(wakeup_reader, READ_BYTES)
                    self._collect_finished_children()
                elif key.data in self.connections_by_child:
                    self._stop_abandoned_child(key.data)

    def _accept(self):
        connection, _ = self.listener.accept()
        if _live_files() != self.live_files:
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
        child = os.fork()
        if child == 0:
            self._answer(connection)
        self.connections_by_child[child] = connection
        self.selector.register(connection, selectors.EVENT_READ, child)

    def _load_again(self):
        os.set_inheritable(self.listener.fileno(), True)
        runner = os.path.join(
            os.path.dirname(self.tool_paths["DOTFILES_HOOK_RUNNER"]), "hook-runner"
        )
        os.execv(
            runner,
            [
                runner,
                "warm_hook_server",
                self.socket_path,
                str(self.listener.fileno()),
            ],
        )

    def _collect_finished_children(self):
        while True:
            try:
                child, _ = os.waitpid(-1, os.WNOHANG)
            except ChildProcessError:
                return
            if child == 0:
                return
            self._forget(child)

    def _stop_abandoned_child(self, child):
        try:
            abandoned = not self.connections_by_child[child].recv(
                1, socket.MSG_PEEK | socket.MSG_DONTWAIT
            )
        except BlockingIOError:
            return
        except OSError:
            abandoned = True
        if abandoned:
            os.kill(child, signal.SIGKILL)
        self.selector.unregister(self.connections_by_child[child])

    def _forget(self, child):
        connection = self.connections_by_child.pop(child, None)
        if connection is None:
            return
        try:
            self.selector.unregister(connection)
        except KeyError:
            pass
        connection.close()

    def _answer(self, connection):
        try:
            signal.set_wakeup_fd(-1)
            signal.signal(signal.SIGCHLD, signal.SIG_DFL)
            self.listener.close()
            reply = self._reply_to(_read_request(connection))
            if reply is not None:
                connection.sendall(reply)
        finally:
            os._exit(0)

    def _reply_to(self, request):
        directory, arguments, environment, hook_input = request
        if _loading_environment(environment) != self.loading_environment:
            return None
        os.chdir(directory)
        os.environ.clear()
        os.environ.update(environment)
        os.environ.update(self.tool_paths)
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


def _loading_environment(environment):
    return [environment.get(name) for name in VARIABLES_READ_WHILE_LOADING]


def _live_files():
    states = []
    for directory in launcher.LIVE_ROOT_DIRECTORIES:
        states += _file_states(directory)
    return states


def _file_states(directory):
    states = []
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.name in ("__pycache__", "__tests__"):
                continue
            if entry.is_dir(follow_symlinks=False):
                states += _file_states(entry.path)
            else:
                status = os.stat(entry.path)
                states.append(
                    (entry.path, status.st_ino, status.st_size, status.st_mtime_ns)
                )
    return states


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
        return os.readlink(f"/proc/{client}/ns/mnt") == os.readlink(
            "/proc/self/ns/mnt"
        )
    except OSError:
        return False


def _read_request(connection):
    header = _read_exactly(connection, REQUEST_HEADER.size)
    context_length, input_length = REQUEST_HEADER.unpack(header)
    context = _read_exactly(connection, context_length)
    hook_input = _read_exactly(connection, input_length)
    directory, *fields = os.fsdecode(context).removesuffix("\0").split("\0")
    end_of_arguments = fields.index("")
    environment = {}
    for variable in fields[end_of_arguments + 1 :]:
        name, separator, value = variable.partition("=")
        if name and separator:
            environment[name] = value
    return directory, fields[:end_of_arguments], environment, hook_input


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


def main(arguments):
    socket_path = arguments[0]
    listener_descriptor = int(arguments[1]) if len(arguments) > 1 else None
    lock = os.open(f"{socket_path}.lock", os.O_RDWR | os.O_CREAT | os.O_CLOEXEC, 0o600)
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        return
    try:
        server = WarmHookServer(socket_path, listener_descriptor)
    except BaseException:
        if listener_descriptor is not None:
            os.unlink(socket_path)
        raise
    server.serve()
