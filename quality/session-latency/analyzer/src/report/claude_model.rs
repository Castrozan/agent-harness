use indexmap::IndexMap;

use crate::report::format::{
    NO_SESSIONS_LINE, SECONDS_PER_HOUR, hours_text, markdown_table, name_text, percentile,
    share_text,
};
use crate::timeline::{ModelRequest, SessionTimeline};

const MODEL_TABLE_LIMIT: usize = 6;
const MINIMUM_RECORDED_API_SECONDS: f64 = 5.0;
const MILLISECONDS_PER_SECOND: f64 = 1000.0;

pub fn report(timelines: &[&SessionTimeline], main_timelines: &[&SessionTimeline]) -> Vec<String> {
    let requests: Vec<&ModelRequest> = timelines
        .iter()
        .flat_map(|timeline| &timeline.model_requests)
        .collect();
    let known: Vec<&ModelRequest> = requests
        .iter()
        .copied()
        .filter(|request| request.start_recorded)
        .collect();
    let heading = format!(
        "\nmodel requests: {} ({} with recorded request start)\n",
        requests.len(),
        known.len()
    );
    let whole: f64 = known.iter().map(|request| request.duration()).sum();
    if whole == 0.0 {
        return vec![heading, NO_SESSIONS_LINE.to_owned()];
    }
    let mut sections = vec![
        heading,
        phase_table(&known, whole),
        String::new(),
        model_table(&known),
    ];
    sections.extend(api_duration_validation(main_timelines));
    sections
}

fn first_block_waits(requests: &[&ModelRequest]) -> Vec<f64> {
    requests
        .iter()
        .filter_map(|request| request.time_to_first_block)
        .collect()
}

fn phase_table(known: &[&ModelRequest], whole: f64) -> String {
    let nonzero = |seconds_of: fn(&ModelRequest) -> f64| -> Vec<f64> {
        known
            .iter()
            .map(|request| seconds_of(request))
            .filter(|&seconds| seconds != 0.0)
            .collect()
    };
    let phases = [
        (
            "wait for first block (TTFB, queue, prompt processing)",
            first_block_waits(known),
        ),
        ("thinking", nonzero(|request| request.thinking_seconds)),
        (
            "streaming tool inputs",
            nonzero(|request| request.tool_input_streaming_seconds),
        ),
    ];
    let attributed: f64 = phases.iter().flat_map(|(_, samples)| samples).sum();
    let unattributed = whole - attributed;
    let durations: Vec<f64> = known.iter().map(|request| request.duration()).collect();
    let mut rows: Vec<Vec<String>> = phases
        .iter()
        .map(|(label, samples)| phase_row(label, samples, whole))
        .collect();
    rows.push(vec![
        "text output and unattributed".to_owned(),
        hours_text(unattributed),
        share_text(unattributed, whole),
        String::new(),
        String::new(),
    ]);
    let mut whole_row = phase_row("whole request", &durations, whole);
    whole_row[2] = "100%".to_owned();
    rows.push(whole_row);
    markdown_table(&["model phase", "time", "share", "p50 s", "p90 s"], rows)
}

fn phase_row(label: &str, samples: &[f64], whole: f64) -> Vec<String> {
    let total = samples.iter().sum();
    vec![
        label.to_owned(),
        hours_text(total),
        share_text(total, whole),
        format!("{:.2}", percentile(samples, 0.5)),
        format!("{:.1}", percentile(samples, 0.9)),
    ]
}

fn model_table(known: &[&ModelRequest]) -> String {
    let mut by_model: IndexMap<&str, Vec<&ModelRequest>> = IndexMap::new();
    for &request in known {
        by_model
            .entry(name_text(&request.model))
            .or_default()
            .push(request);
    }
    by_model.sort_by(|_, left, _, right| right.len().cmp(&left.len()));
    markdown_table(
        &["model", "requests", "p50 s", "p90 s", "TTFB p50 s", "output tok/s"],
        by_model
            .iter()
            .take(MODEL_TABLE_LIMIT)
            .map(|(model, requests)| model_row(model, requests)),
    )
}

fn model_row(model: &str, requests: &[&ModelRequest]) -> Vec<String> {
    let durations: Vec<f64> = requests.iter().map(|request| request.duration()).collect();
    let output_tokens: u64 = requests.iter().map(|request| request.output_tokens).sum();
    let streaming_seconds: f64 = requests
        .iter()
        .map(|request| request.duration() - request.time_to_first_block.unwrap_or(0.0))
        .sum();
    vec![
        model.to_owned(),
        requests.len().to_string(),
        format!("{:.1}", percentile(&durations, 0.5)),
        format!("{:.1}", percentile(&durations, 0.9)),
        format!("{:.2}", percentile(&first_block_waits(requests), 0.5)),
        format!("{:.0}", output_tokens as f64 / streaming_seconds.max(1.0)),
    ]
}

fn api_duration_validation(main_timelines: &[&SessionTimeline]) -> Option<String> {
    let comparisons: Vec<(f64, f64)> = main_timelines
        .iter()
        .filter(|timeline| !timeline.api_request_starts.is_empty())
        .filter_map(|timeline| {
            let recorded = timeline.cost.as_ref()?.total_api_duration_milliseconds?;
            let derived = timeline
                .model_requests
                .iter()
                .map(ModelRequest::duration)
                .sum();
            (recorded != 0.0).then_some((derived, recorded / MILLISECONDS_PER_SECOND))
        })
        .collect();
    if comparisons.is_empty() {
        return None;
    }
    let ratios: Vec<f64> = comparisons
        .iter()
        .filter(|(_, recorded)| *recorded > MINIMUM_RECORDED_API_SECONDS)
        .map(|(derived, recorded)| derived / recorded)
        .collect();
    let derived: f64 = comparisons.iter().map(|(derived, _)| derived).sum();
    let recorded: f64 = comparisons.iter().map(|(_, recorded)| recorded).sum();
    Some(format!(
        "\nvalidation vs harness-recorded totalAPIDuration: {} sessions, ratio derived/recorded \
         p25={:.2} p50={:.2} p75={:.2}; sum derived={:.1}h recorded={:.1}h",
        ratios.len(),
        percentile(&ratios, 0.25),
        percentile(&ratios, 0.5),
        percentile(&ratios, 0.75),
        derived / SECONDS_PER_HOUR,
        recorded / SECONDS_PER_HOUR,
    ))
}
