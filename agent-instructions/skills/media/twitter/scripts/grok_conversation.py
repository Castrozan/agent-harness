import json
from dataclasses import dataclass
from pathlib import Path

CONVERSATION_ENDPOINT = "/rest/app-chat/conversations/new"
CONVERSATION_REQUEST_SCRIPT = Path(__file__).with_name("grok-conversation-request.js")
GROK_EXIT_CODE = 1


@dataclass(frozen=True)
class GrokMode:
    model_name: str
    model_mode: str


GROK_MODES = {
    "fast": GrokMode("grok-3", "MODEL_MODE_FAST"),
    "auto": GrokMode("grok-4-auto", "MODEL_MODE_AUTO"),
    "expert": GrokMode("grok-4", "MODEL_MODE_EXPERT"),
}


class GrokSearchError(Exception):
    def __init__(self, message, exit_code=GROK_EXIT_CODE):
        super().__init__(message)
        self.exit_code = exit_code


def conversation_request_body(prompt, mode):
    return {
        "temporary": True,
        "modelName": mode.model_name,
        "modelMode": mode.model_mode,
        "message": prompt,
        "fileAttachments": [],
        "imageAttachments": [],
        "disableSearch": False,
        "enableImageGeneration": False,
        "returnImageBytes": False,
        "toolOverrides": {},
        "sendFinalMetadata": True,
    }


def conversation_page_function(request_body, timeout_seconds):
    return (
        CONVERSATION_REQUEST_SCRIPT.read_text()
        .replace("__TIMEOUT_MILLISECONDS__", str(timeout_seconds * 1000))
        .replace("__ENDPOINT__", json.dumps(CONVERSATION_ENDPOINT))
        .replace("__BODY__", json.dumps(request_body, ensure_ascii=False))
    )


def checked_answer(answer):
    if "error" in answer:
        raise GrokSearchError(f"{answer['error']} {answer.get('detail', '')}".strip())
    unique_posts = {post["url"]: post for post in answer["xposts"]}
    return {**answer, "xposts": list(unique_posts.values())}


def format_answer(answer):
    lines = [answer["message"].strip()]
    if answer["xposts"]:
        lines += ["", f"X posts Grok searched ({len(answer['xposts'])}):"]
        lines += [
            f"- {post['url']} @{post['username']} {post['createTime']}"
            for post in answer["xposts"]
        ]
    return "\n".join(lines)
