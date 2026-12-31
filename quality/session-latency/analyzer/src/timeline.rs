use serde::Serialize;

#[derive(Clone, Copy, PartialEq, Eq, Serialize)]
#[serde(rename_all = "lowercase")]
pub enum Harness {
    Claude,
    Codex,
}

pub const REPORTED_HARNESSES: [Harness; 2] = [Harness::Claude, Harness::Codex];

impl Harness {
    pub fn name(self) -> &'static str {
        match self {
            Harness::Claude => "claude",
            Harness::Codex => "codex",
        }
    }
}

#[derive(Serialize)]
pub struct ToolCall {
    pub name: Option<String>,
    pub command: Option<String>,
    pub start: f64,
    pub end: f64,
    pub run_in_background: bool,
    pub permission_source: Option<String>,
    pub is_error: bool,
    pub result_size: usize,
    pub input_size: usize,
}

impl ToolCall {
    pub fn duration(&self) -> f64 {
        self.end - self.start
    }
}

#[derive(Serialize)]
pub struct ModelRequest {
    pub start: f64,
    pub end: f64,
    pub thinking_seconds: f64,
    pub tool_input_streaming_seconds: f64,
    pub time_to_first_block: Option<f64>,
    pub start_recorded: bool,
    pub output_tokens: u64,
    pub model: Option<String>,
    pub tool_use_count: usize,
    pub first_block_time: f64,
}

impl ModelRequest {
    pub fn duration(&self) -> f64 {
        self.end - self.start
    }
}

#[derive(Serialize)]
pub struct CodexModelItem {
    pub start: f64,
    pub end: f64,
    pub kind: String,
    pub model: Option<String>,
}

impl CodexModelItem {
    pub fn duration(&self) -> f64 {
        self.end - self.start
    }
}

#[derive(Clone, Serialize)]
pub struct CostState {
    pub total_api_duration_milliseconds: Option<f64>,
    pub total_tool_duration_milliseconds: Option<f64>,
    pub total_duration_milliseconds: Option<f64>,
}

#[derive(Serialize)]
pub struct WallTimeSample {
    pub derived_seconds: f64,
    pub reported_seconds: f64,
}

#[derive(Serialize)]
pub struct SessionTimeline {
    pub harness: Harness,
    pub path: String,
    pub is_sidechain: bool,
    pub model_requests: Vec<ModelRequest>,
    pub codex_model_items: Vec<CodexModelItem>,
    pub tool_calls: Vec<ToolCall>,
    pub prompt_times: Vec<f64>,
    pub api_request_starts: Vec<f64>,
    pub cost: Option<CostState>,
    pub wall_time_samples: Vec<WallTimeSample>,
}
