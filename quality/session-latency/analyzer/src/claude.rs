use std::collections::{HashMap, HashSet};
use std::fmt;
use std::io;
use std::path::Path;

use indexmap::IndexMap;
use serde::Deserialize;
use serde::de::{Deserializer, IgnoredAny, SeqAccess, Visitor};
use sonic_rs::{JsonValueTrait, LazyValue};

use crate::rows::{epoch_seconds, read_rows};
use crate::timeline::{CostState, Harness, ModelRequest, SessionTimeline, ToolCall};

pub const SUBAGENT_PATH_MARKER: &str = "/subagents/";
const MILLISECONDS_PER_SECOND: f64 = 1000.0;
const BASH_TOOL_NAME: &str = "Bash";

const REQUEST_BLOB_ROW_START: &[u8] = b"{\"type\":\"api-request-blob\"";

#[derive(Deserialize)]
#[serde(rename_all = "camelCase")]
struct TranscriptRow<'a> {
    #[serde(rename = "type")]
    kind: Option<String>,
    timestamp: Option<String>,
    uuid: Option<String>,
    is_sidechain: Option<bool>,
    is_meta: Option<bool>,
    prompt_id: Option<IgnoredAny>,
    #[serde(rename = "sourceToolUseID")]
    source_tool_use_id: Option<IgnoredAny>,
    request_id: Option<String>,
    thinking_duration_ms: Option<f64>,
    tool_input_stream_ms: Option<f64>,
    #[serde(borrow)]
    message: Option<Message<'a>>,
    permission_decision: Option<PermissionDecision>,
    #[serde(rename = "totalAPIDuration")]
    total_api_duration: Option<f64>,
    total_tool_duration: Option<f64>,
    total_duration: Option<f64>,
}

#[derive(Deserialize)]
struct PermissionDecision {
    source: Option<String>,
}

#[derive(Deserialize)]
struct Message<'a> {
    id: Option<String>,
    model: Option<String>,
    usage: Option<Usage>,
    #[serde(borrow, default)]
    content: ContentBlocks<'a>,
}

#[derive(Deserialize)]
struct Usage {
    output_tokens: Option<u64>,
}

#[derive(Default)]
struct ContentBlocks<'a>(Vec<ContentBlock<'a>>);

#[derive(Deserialize)]
struct ContentBlock<'a> {
    #[serde(rename = "type")]
    kind: Option<String>,
    id: Option<String>,
    name: Option<String>,
    tool_use_id: Option<String>,
    is_error: Option<bool>,
    #[serde(borrow)]
    input: Option<LazyValue<'a>>,
    #[serde(borrow)]
    content: Option<LazyValue<'a>>,
}

#[derive(Default, Deserialize)]
struct ToolInput {
    command: Option<sonic_rs::Value>,
    run_in_background: Option<sonic_rs::Value>,
}

impl<'de: 'a, 'a> Deserialize<'de> for ContentBlocks<'a> {
    fn deserialize<D: Deserializer<'de>>(deserializer: D) -> Result<Self, D::Error> {
        struct BlocksVisitor;

        impl<'de> Visitor<'de> for BlocksVisitor {
            type Value = ContentBlocks<'de>;

            fn expecting(&self, formatter: &mut fmt::Formatter) -> fmt::Result {
                formatter.write_str("message content")
            }

            fn visit_str<E>(self, _: &str) -> Result<Self::Value, E> {
                Ok(ContentBlocks::default())
            }

            fn visit_unit<E>(self) -> Result<Self::Value, E> {
                Ok(ContentBlocks::default())
            }

            fn visit_seq<A: SeqAccess<'de>>(self, mut items: A) -> Result<Self::Value, A::Error> {
                let mut blocks = Vec::new();
                while let Some(block) = items.next_element()? {
                    blocks.push(block);
                }
                Ok(ContentBlocks(blocks))
            }
        }

        deserializer.deserialize_any(BlocksVisitor)
    }
}

enum ClaudeRow {
    Cost(CostState),
    Timed {
        uuid: Option<String>,
        when: f64,
        is_sidechain: bool,
        event: ClaudeEvent,
    },
}

enum ClaudeEvent {
    ApiRequest,
    Assistant {
        request_identifier: Option<String>,
        model: Option<String>,
        output_tokens: Option<u64>,
        blocks: Vec<AssistantBlock>,
        tool_uses: Vec<(Option<String>, PendingToolCall)>,
    },
    User {
        results: Vec<ToolResult>,
        can_be_prompt: bool,
    },
    Other,
}

struct AssistantBlock {
    timestamp: f64,
    is_tool_use: bool,
    thinking_milliseconds: f64,
    tool_input_stream_milliseconds: f64,
}

struct PendingToolCall {
    start: f64,
    name: Option<String>,
    command: Option<String>,
    run_in_background: bool,
    input_size: usize,
}

struct ToolResult {
    tool_use_id: Option<String>,
    permission_source: Option<String>,
    is_error: bool,
    size: usize,
}

struct RequestBlocks {
    model: Option<String>,
    output_tokens: u64,
    blocks: Vec<AssistantBlock>,
}

pub fn parse_claude_transcript(path: &str, size: u64) -> io::Result<SessionTimeline> {
    let rows = read_rows(Path::new(path), size, parse_line)?;
    Ok(build_timeline(path, rows))
}

fn parse_line(line: &[u8]) -> Option<ClaudeRow> {
    if line.starts_with(REQUEST_BLOB_ROW_START) {
        return None;
    }
    let row: TranscriptRow = sonic_rs::from_slice(line).ok()?;
    if row.kind.as_deref() == Some("cost-state") {
        return Some(ClaudeRow::Cost(CostState {
            total_api_duration_milliseconds: row.total_api_duration,
            total_tool_duration_milliseconds: row.total_tool_duration,
            total_duration_milliseconds: row.total_duration,
        }));
    }
    let when = epoch_seconds(row.timestamp.as_deref()?)?;
    Some(ClaudeRow::Timed {
        uuid: row.uuid.clone(),
        when,
        is_sidechain: row.is_sidechain == Some(true),
        event: event_of(row, when),
    })
}

fn event_of(row: TranscriptRow, when: f64) -> ClaudeEvent {
    match row.kind.as_deref() {
        Some("api-request") => ClaudeEvent::ApiRequest,
        Some("assistant") => assistant_event(row, when),
        Some("user") => user_event(row),
        _ => ClaudeEvent::Other,
    }
}

fn assistant_event(row: TranscriptRow, when: f64) -> ClaudeEvent {
    let (message_id, model, usage, content) = match row.message {
        Some(message) => (message.id, message.model, message.usage, message.content.0),
        None => (None, None, None, Vec::new()),
    };
    let blocks = content
        .iter()
        .enumerate()
        .map(|(index, block)| AssistantBlock {
            timestamp: when,
            is_tool_use: is_tool_use(block),
            thinking_milliseconds: first_only(index, row.thinking_duration_ms),
            tool_input_stream_milliseconds: first_only(index, row.tool_input_stream_ms),
        })
        .collect();
    ClaudeEvent::Assistant {
        request_identifier: row.request_id.or(message_id),
        model,
        output_tokens: usage.and_then(|usage| usage.output_tokens),
        blocks,
        tool_uses: content
            .into_iter()
            .filter(is_tool_use)
            .map(|block| (block.id.clone(), pending_tool_call(block, when)))
            .collect(),
    }
}

fn is_tool_use(block: &ContentBlock) -> bool {
    block.kind.as_deref() == Some("tool_use")
}

fn first_only(index: usize, milliseconds: Option<f64>) -> f64 {
    if index == 0 { milliseconds.unwrap_or(0.0) } else { 0.0 }
}

fn pending_tool_call(block: ContentBlock, when: f64) -> PendingToolCall {
    let input: ToolInput = block
        .input
        .as_ref()
        .and_then(|raw| sonic_rs::from_str(raw.as_raw_str()).ok())
        .unwrap_or_default();
    let is_bash = block.name.as_deref() == Some(BASH_TOOL_NAME);
    PendingToolCall {
        start: when,
        command: input
            .command
            .filter(|_| is_bash)
            .and_then(|command| command.as_str().map(str::to_owned)),
        name: block.name,
        run_in_background: input
            .run_in_background
            .is_some_and(|flag| flag.as_bool() == Some(true)),
        input_size: raw_size(&block.input),
    }
}

fn raw_size(raw: &Option<LazyValue>) -> usize {
    raw.as_ref().map_or(0, |raw| raw.as_raw_str().len())
}

fn user_event(row: TranscriptRow) -> ClaudeEvent {
    let permission_source = row.permission_decision.and_then(|decision| decision.source);
    let content = row.message.map(|message| message.content.0).unwrap_or_default();
    ClaudeEvent::User {
        results: content
            .into_iter()
            .filter(|block| block.kind.as_deref() == Some("tool_result"))
            .map(|block| ToolResult {
                tool_use_id: block.tool_use_id,
                permission_source: permission_source.clone(),
                is_error: block.is_error == Some(true),
                size: raw_size(&block.content),
            })
            .collect(),
        can_be_prompt: row.is_meta != Some(true)
            && row.prompt_id.is_some()
            && row.source_tool_use_id.is_none(),
    }
}

fn build_timeline(path: &str, rows: Vec<ClaudeRow>) -> SessionTimeline {
    let mut timeline = SessionTimeline {
        harness: Harness::Claude,
        path: path.to_owned(),
        is_sidechain: path.contains(SUBAGENT_PATH_MARKER),
        model_requests: Vec::new(),
        codex_model_items: Vec::new(),
        tool_calls: Vec::new(),
        prompt_times: Vec::new(),
        api_request_starts: Vec::new(),
        cost: None,
        wall_time_samples: Vec::new(),
    };
    let mut seen_uuids = HashSet::with_capacity(rows.len());
    let mut pending_tool_calls = HashMap::new();
    let mut requests: IndexMap<Option<String>, RequestBlocks> = IndexMap::new();
    for row in rows {
        let (uuid, when, is_sidechain, event) = match row {
            ClaudeRow::Cost(cost) => {
                timeline.cost = Some(cost);
                continue;
            }
            ClaudeRow::Timed { uuid, when, is_sidechain, event } => {
                (uuid, when, is_sidechain, event)
            }
        };
        if uuid.is_some_and(|uuid| !seen_uuids.insert(uuid)) {
            continue;
        }
        timeline.is_sidechain |= is_sidechain;
        match event {
            ClaudeEvent::ApiRequest => timeline.api_request_starts.push(when),
            ClaudeEvent::Assistant {
                request_identifier,
                model,
                output_tokens,
                blocks,
                tool_uses,
            } => {
                let request = requests.entry(request_identifier).or_insert(RequestBlocks {
                    model,
                    output_tokens: 0,
                    blocks: Vec::new(),
                });
                request.output_tokens = output_tokens
                    .filter(|&tokens| tokens > 0)
                    .unwrap_or(request.output_tokens);
                request.blocks.extend(blocks);
                pending_tool_calls.extend(tool_uses);
            }
            ClaudeEvent::User { results, can_be_prompt } => {
                let finished_before = timeline.tool_calls.len();
                for result in results {
                    if let Some(pending) = pending_tool_calls.remove(&result.tool_use_id) {
                        timeline.tool_calls.push(finished_tool_call(pending, result, when));
                    }
                }
                if can_be_prompt && timeline.tool_calls.len() == finished_before {
                    timeline.prompt_times.push(when);
                }
            }
            ClaudeEvent::Other => {}
        }
    }
    timeline.api_request_starts.sort_by(f64::total_cmp);
    timeline.model_requests = build_model_requests(requests, &timeline.api_request_starts);
    timeline
}

fn finished_tool_call(pending: PendingToolCall, result: ToolResult, end: f64) -> ToolCall {
    ToolCall {
        name: pending.name,
        command: pending.command,
        start: pending.start,
        end,
        run_in_background: pending.run_in_background,
        permission_source: result.permission_source,
        is_error: result.is_error,
        result_size: result.size,
        input_size: pending.input_size,
    }
}

fn build_model_requests(
    requests: IndexMap<Option<String>, RequestBlocks>,
    api_request_starts: &[f64],
) -> Vec<ModelRequest> {
    let mut unclaimed_starts = api_request_starts;
    let mut previous_end = 0.0;
    let mut model_requests = Vec::with_capacity(requests.len());
    for request in requests.into_values() {
        let Some(first_block) = request
            .blocks
            .iter()
            .min_by(|left, right| left.timestamp.total_cmp(&right.timestamp))
        else {
            continue;
        };
        let elapsed_count =
            unclaimed_starts.partition_point(|&start| start <= first_block.timestamp);
        let (elapsed_starts, later_starts) = unclaimed_starts.split_at(elapsed_count);
        unclaimed_starts = later_starts;
        let recorded_start = elapsed_starts
            .iter()
            .copied()
            .find(|&start| start >= previous_end);
        let model_request = to_model_request(&request, first_block, recorded_start);
        previous_end = model_request.end;
        model_requests.push(model_request);
    }
    model_requests
}

fn to_model_request(
    request: &RequestBlocks,
    first_block: &AssistantBlock,
    recorded_start: Option<f64>,
) -> ModelRequest {
    let blocks = &request.blocks;
    let first_block_time = first_block.timestamp;
    let lead_milliseconds =
        first_block.thinking_milliseconds + first_block.tool_input_stream_milliseconds;
    let lead_seconds = lead_milliseconds / MILLISECONDS_PER_SECOND;
    let has_lead = lead_milliseconds != 0.0;
    ModelRequest {
        start: recorded_start.unwrap_or(first_block_time - lead_seconds),
        end: blocks
            .iter()
            .map(|block| block.timestamp)
            .fold(first_block_time, f64::max),
        thinking_seconds: seconds_of(blocks, |block| block.thinking_milliseconds),
        tool_input_streaming_seconds: seconds_of(blocks, |block| {
            block.tool_input_stream_milliseconds
        }),
        time_to_first_block: recorded_start
            .filter(|_| has_lead)
            .map(|start| (first_block_time - lead_seconds - start).max(0.0)),
        start_recorded: recorded_start.is_some(),
        output_tokens: request.output_tokens,
        model: request.model.clone(),
        tool_use_count: blocks.iter().filter(|block| block.is_tool_use).count(),
        first_block_time,
    }
}

fn seconds_of(blocks: &[AssistantBlock], milliseconds: impl Fn(&AssistantBlock) -> f64) -> f64 {
    blocks.iter().map(milliseconds).sum::<f64>() / MILLISECONDS_PER_SECOND
}
