import json
import subprocess


class FakeRexServer:
    def __init__(self) -> None:
        self.blocks: dict[str, dict] = {}
        self.invocations: list[list[str]] = []
        self.terminal_input: list[tuple[str, str]] = []
        self.on_enter = None
        self.on_block_method = None
        self.publish_event = None

    def with_block(
        self,
        block_id,
        window_label,
        application=None,
        owner_pid=None,
        foreground_pid=None,
        cwd=None,
        resume_command=None,
    ):
        self.blocks[block_id] = {
            "session_id": "session:fake",
            "window_label": window_label,
            "record": None
            if application is None
            else {
                "state": "idle",
                "app": application,
                "effective_app": application,
                "owner": {"pid": owner_pid, "name": "agent"},
            },
            "foreground": {"pid": foreground_pid, "cwd": cwd},
            "resume": []
            if resume_command is None
            else [
                {"owner": {"pid": owner_pid}, "chosen": True, "command": resume_command}
            ],
        }
        return self

    def install_into(self, transport_package, monkeypatch):
        monkeypatch.setattr(transport_package.rex_command, "run_rex_command", self.run)
        return transport_package.rex.RexMultiplexer(self._event_stream)

    def emit_window_event(self):
        self.publish_event(
            {
                "type": "session_event",
                "payload": {"event": {"type": "window_created", "payload": {}}},
            }
        )

    def emit_block_event(self, block_id, name, payload):
        self.publish_event(
            {
                "type": "session_event",
                "payload": {
                    "session_id": "session:fake",
                    "event": {
                        "type": "block_event",
                        "payload": {
                            "block_id": block_id,
                            "name": name,
                            "payload": payload,
                        },
                    },
                },
            }
        )

    def _event_stream(self, on_event, on_connection_change):
        self.publish_event = on_event
        return type("FakeEventStream", (), {"start": lambda stream: None})()

    def run(self, arguments):
        self.invocations.append(arguments)
        if arguments == ["ls", "--json"]:
            session_ids = sorted(
                {block["session_id"] for block in self.blocks.values()}
            )
            return self._answer(
                {"sessions": [{"session_id": session_id} for session_id in session_ids]}
            )
        if arguments[:2] == ["send-key", "-b"]:
            self.terminal_input.append(("key", arguments[3]))
            if arguments[3] in {"enter", "ctrl+enter"} and self.on_enter:
                self.on_enter()
            return self._answer({})
        session_id, method, request = (
            arguments[3],
            arguments[4],
            json.loads(arguments[5]),
        )
        if method == "session.view":
            return self._answer(self._session_view(session_id))
        if self.blocks[request["block_id"]]["session_id"] != session_id:
            return subprocess.CompletedProcess(["rex"], 3, "", "block not found")
        if method == "block.event":
            self.terminal_input.append(("paste", request["event"]["payload"]["text"]))
            return self._answer({})
        answer = self._block_method(request["block_id"], request["method"])
        if self.on_block_method:
            self.on_block_method(request["block_id"], request["method"])
        return self._answer(answer)

    def _session_view(self, session_id):
        return {
            "windows": [
                {
                    "label": block["window_label"],
                    "layers": [
                        {
                            "blocks": [
                                {
                                    "block_id": block_id,
                                    "creator_name": "com.superlogical.terminal",
                                }
                            ]
                        }
                    ],
                }
                for block_id, block in self.blocks.items()
                if block["session_id"] == session_id
            ]
        }

    def _block_method(self, block_id, method):
        block = self.blocks[block_id]
        if method == "program_status":
            return {"records": [block["record"]] if block["record"] else []}
        if method == "process":
            return {"foreground": block["foreground"]}
        return {"records": block["resume"]}

    @staticmethod
    def _answer(result):
        return subprocess.CompletedProcess(["rex"], 0, json.dumps(result), "")
