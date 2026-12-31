use std::collections::HashMap;
use std::io;
use std::path::Path;
use std::sync::LazyLock;

use memchr::memmem;
use regex::Regex;
use serde::Deserialize;
use serde_json::Value;
use serde_json::value::RawValue;

use crate::rows::{epoch_seconds, read_rows};
use crate::timeline::{CodexModelItem, Harness, SessionTimeline, ToolCall, WallTimeSample};

const SKIPPED_LINE_MARKERS: [(&[u8], usize); 2] =
    [(b"\"world_state\"", 80), (b"\"additional_tools\"", 120)];
const OUTPUT_EXCERPT_LENGTH: usize = 400;
const TOOL_CALL_ITEM_KIND: &str = "tool_call";
const SHELL_TOOL_NAME: &str = "shell";
const SHELL_LAUNCHER_ARGUMENTS: [&str; 2] = ["bash", "-lc"];

static WALL_TIME_PATTERN: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"Wall time:? ([0-9.]+) seconds").unwrap());
static FAILURE_PATTERN: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r#"exit_code\\?":\s*[1-9]|Process exited with code [1-9]"#).unwrap()
});
static COMMAND_ARGUMENT_PATTERN: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(r#"cmd\s*:\s*("(?:[^"\\]|\\.)*"|`(?:[^`\\]|\\.)*`|'(?:[^'\\]|\\.)*')"#).unwrap()
});

#[derive(Deserialize)]
struct RolloutRow<'a> {
    #[serde(rename = "type")]
    kind: String,
    timestamp: String,
    #[serde(borrow)]
    payload: Option<&'a RawValue>,
}

#[derive(Default, Deserialize)]
struct Payload<'a> {
    #[serde(rename = "type")]
    kind: Option<String>,
    role: Option<String>,
    model: Option<String>,
    name: Option<String>,
    call_id: Option<String>,
    input: Option<Value>,
    arguments: Option<Value>,
    #[serde(borrow)]
    output: Option<&'a RawValue>,
}

struct CodexRow {
    when: f64,
    event: CodexEvent,
}

enum CodexEvent {
    Model(Option<String>),
    Prompt,
    ConversationInput,
    ModelItem(String),
    Call {
        call_id: Option<String>,
        name: Option<String>,
        command: Option<String>,
    },
    Output {
        call_id: Option<String>,
        is_error: bool,
        size: usize,
        reported_seconds: Option<f64>,
    },
}

struct PendingCall {
    start: f64,
    name: Option<String>,
    command: Option<String>,
}

pub fn parse_codex_rollout(path: &str, size: u64) -> io::Result<SessionTimeline> {
    let rows = read_rows(Path::new(path), size, parse_line)?;
    Ok(build_timeline(path, rows))
}

fn parse_line(line: &[u8]) -> Option<CodexRow> {
    if !line.starts_with(b"{\"timestamp\"") || is_skipped(line) {
        return None;
    }
    let row: RolloutRow = serde_json::from_slice(line).ok()?;
    if !matches!(row.kind.as_str(), "turn_context" | "event_msg" | "response_item") {
        return None;
    }
    let payload: Payload = match row.payload {
        Some(raw) => serde_json::from_str(raw.get()).ok()?,
        None => Payload::default(),
    };
    Some(CodexRow {
        when: epoch_seconds(&row.timestamp)?,
        event: event_of(&row.kind, payload)?,
    })
}

fn is_skipped(line: &[u8]) -> bool {
    SKIPPED_LINE_MARKERS
        .iter()
        .any(|&(marker, limit)| memmem::find(&line[..line.len().min(limit)], marker).is_some())
}

fn event_of(row_kind: &str, payload: Payload) -> Option<CodexEvent> {
    let payload_kind = payload.kind.as_deref().unwrap_or_default();
    match (row_kind, payload_kind) {
        ("turn_context", _) => Some(CodexEvent::Model(payload.model)),
        ("event_msg", "task_started" | "user_message") => Some(CodexEvent::Prompt),
        ("response_item", "function_call" | "custom_tool_call" | "local_shell_call") => {
            Some(call_event(payload))
        }
        ("response_item", "function_call_output" | "custom_tool_call_output") => {
            Some(output_event(payload))
        }
        ("response_item", "reasoning" | "message") => {
            match (payload.role.as_deref(), payload_kind) {
                (Some("user" | "developer"), "message") => Some(CodexEvent::ConversationInput),
                (Some("user" | "developer"), _) => None,
                _ => Some(CodexEvent::ModelItem(payload_kind.to_owned())),
            }
        }
        _ => None,
    }
}

fn call_event(payload: Payload) -> CodexEvent {
    let raw_arguments = payload
        .input
        .filter(is_truthy)
        .or(payload.arguments)
        .and_then(|arguments| arguments.as_str().map(str::to_owned));
    let command = raw_arguments.as_deref().and_then(command_from_arguments);
    CodexEvent::Call {
        call_id: payload.call_id,
        name: match command {
            Some(_) => Some(SHELL_TOOL_NAME.to_owned()),
            None => payload.name,
        },
        command,
    }
}

fn is_truthy(value: &Value) -> bool {
    match value {
        Value::Null => false,
        Value::Bool(flag) => *flag,
        Value::Number(number) => number.as_f64() != Some(0.0),
        Value::String(text) => !text.is_empty(),
        Value::Array(items) => !items.is_empty(),
        Value::Object(fields) => !fields.is_empty(),
    }
}

fn command_from_arguments(raw_arguments: &str) -> Option<String> {
    if let Some(captures) = COMMAND_ARGUMENT_PATTERN.captures(raw_arguments) {
        return Some(decode_quoted_command(&captures[1]));
    }
    let arguments: Value = serde_json::from_str(raw_arguments).ok()?;
    let candidate = ["cmd", "command"]
        .iter()
        .filter_map(|key| arguments.get(key))
        .find(|value| is_truthy(value))?;
    match candidate {
        Value::String(command) => Some(command.clone()),
        Value::Array(parts) => {
            let parts: Vec<&str> = parts.iter().map(Value::as_str).collect::<Option<_>>()?;
            let launched = parts.strip_prefix(&SHELL_LAUNCHER_ARGUMENTS).unwrap_or(&parts);
            Some(launched.join(" "))
        }
        _ => None,
    }
}

fn decode_quoted_command(quoted_literal: &str) -> String {
    serde_json::from_str(quoted_literal)
        .unwrap_or_else(|_| quoted_literal[1..quoted_literal.len() - 1].to_owned())
}

fn output_event(payload: Payload) -> CodexEvent {
    let raw_output = payload.output.map_or("null", RawValue::get);
    let text: String = match serde_json::from_str::<String>(raw_output) {
        Ok(text) => text,
        Err(_) => raw_output.chars().take(OUTPUT_EXCERPT_LENGTH).collect(),
    };
    let excerpt_end = text
        .char_indices()
        .nth(OUTPUT_EXCERPT_LENGTH)
        .map_or(text.len(), |(index, _)| index);
    CodexEvent::Output {
        call_id: payload.call_id,
        is_error: FAILURE_PATTERN.is_match(&text),
        size: text.chars().count(),
        reported_seconds: WALL_TIME_PATTERN
            .captures(&text[..excerpt_end])
            .and_then(|captures| captures[1].parse().ok()),
    }
}

fn build_timeline(path: &str, rows: Vec<CodexRow>) -> SessionTimeline {
    let mut timeline = SessionTimeline {
        harness: Harness::Codex,
        path: path.to_owned(),
        is_sidechain: false,
        model_requests: Vec::new(),
        codex_model_items: Vec::new(),
        tool_calls: Vec::new(),
        prompt_times: Vec::new(),
        api_request_starts: Vec::new(),
        cost: None,
        wall_time_samples: Vec::new(),
    };
    let mut pending_calls = HashMap::new();
    let mut model = None;
    let mut previous_event_time = None;
    for CodexRow { when, event } in rows {
        let model_item_kind = match event {
            CodexEvent::Model(current) => {
                model = current;
                continue;
            }
            CodexEvent::Prompt => {
                timeline.prompt_times.push(when);
                None
            }
            CodexEvent::ConversationInput => None,
            CodexEvent::ModelItem(kind) => Some(kind),
            CodexEvent::Call { call_id, name, command } => {
                pending_calls.insert(call_id, PendingCall { start: when, name, command });
                Some(TOOL_CALL_ITEM_KIND.to_owned())
            }
            CodexEvent::Output { call_id, is_error, size, reported_seconds } => {
                if let Some(pending) = pending_calls.remove(&call_id) {
                    timeline.wall_time_samples.extend(reported_seconds.map(
                        |reported_seconds| WallTimeSample {
                            derived_seconds: when - pending.start,
                            reported_seconds,
                        },
                    ));
                    timeline.tool_calls.push(ToolCall {
                        name: pending.name,
                        command: pending.command,
                        start: pending.start,
                        end: when,
                        run_in_background: false,
                        permission_source: None,
                        is_error,
                        result_size: size,
                        input_size: 0,
                    });
                }
                None
            }
        };
        if let (Some(kind), Some(start)) = (model_item_kind, previous_event_time) {
            timeline.codex_model_items.push(CodexModelItem {
                start,
                end: when,
                kind,
                model: model.clone(),
            });
        }
        previous_event_time = Some(when);
    }
    timeline
}
