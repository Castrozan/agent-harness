use indexmap::IndexMap;

use crate::command_signature::command_signature;
use crate::report::format::{
    DurationsByName, hours_text, markdown_table, name_text, percentile, statistics_header,
    statistics_row,
};
use crate::timeline::{SessionTimeline, ToolCall};

const TOOL_TABLE_LIMIT: usize = 14;
const SHELL_SIGNATURE_TABLE_LIMIT: usize = 30;
const FREQUENT_SIGNATURE_TABLE_LIMIT: usize = 20;
const SECONDS_PER_MINUTE: f64 = 60.0;
const LATENCY_BUCKETS: [(&str, f64, f64); 4] = [
    ("<1s", 0.0, 1.0),
    ("1-10s", 1.0, 10.0),
    ("10-60s", 10.0, 60.0),
    (">60s", 60.0, 1e12),
];

pub fn report(timelines: &[&SessionTimeline]) -> Vec<String> {
    let tool_calls: Vec<&ToolCall> = timelines
        .iter()
        .flat_map(|timeline| &timeline.tool_calls)
        .collect();
    let mut sections = vec![
        format!("\ntool calls: {}\n", tool_calls.len()),
        tool_table(&tool_calls),
        String::new(),
        latency_bucket_table(&tool_calls),
    ];
    sections.extend(shell_report(&tool_calls));
    sections
}

fn total_or_one(tool_calls: &[&ToolCall]) -> f64 {
    let total: f64 = tool_calls.iter().map(|call| call.duration()).sum();
    if total == 0.0 { 1.0 } else { total }
}

fn longest_first<Name: AsRef<str>>(
    durations_by_name: &IndexMap<Name, Vec<f64>>,
) -> Vec<(&str, &[f64])> {
    sorted_descending(durations_by_name, |durations| durations.iter().sum())
}

fn sorted_descending<Name: AsRef<str>>(
    durations_by_name: &IndexMap<Name, Vec<f64>>,
    weight: impl Fn(&[f64]) -> f64,
) -> Vec<(&str, &[f64])> {
    let mut entries: Vec<(&str, &[f64])> = durations_by_name
        .iter()
        .map(|(name, durations)| (name.as_ref(), durations.as_slice()))
        .collect();
    entries.sort_by(|left, right| weight(right.1).total_cmp(&weight(left.1)));
    entries
}

fn tool_table(tool_calls: &[&ToolCall]) -> String {
    let mut by_name = DurationsByName::new();
    for call in tool_calls {
        by_name
            .entry(name_text(&call.name))
            .or_default()
            .push(call.duration());
    }
    let total = total_or_one(tool_calls);
    markdown_table(
        &statistics_header(&["tool", "calls"]),
        longest_first(&by_name)
            .into_iter()
            .take(TOOL_TABLE_LIMIT)
            .map(|(name, durations)| statistics_row(name, durations, total)),
    )
}

fn latency_bucket_table(tool_calls: &[&ToolCall]) -> String {
    let total = total_or_one(tool_calls);
    let call_count = tool_calls.len().max(1) as f64;
    markdown_table(
        &["tool latency bucket", "share of calls", "share of tool time"],
        LATENCY_BUCKETS.map(|(label, lower_seconds, upper_seconds)| {
            let members: Vec<f64> = tool_calls
                .iter()
                .map(|call| call.duration())
                .filter(|&duration| lower_seconds <= duration && duration < upper_seconds)
                .collect();
            vec![
                label.to_owned(),
                format!("{:.1}%", 100.0 * members.len() as f64 / call_count),
                format!("{:.1}%", 100.0 * members.iter().sum::<f64>() / total),
            ]
        }),
    )
}

fn shell_report(tool_calls: &[&ToolCall]) -> Vec<String> {
    let mut by_signature: IndexMap<String, Vec<f64>> = IndexMap::new();
    let mut shell_calls = Vec::new();
    for &call in tool_calls {
        if let Some(command) = call.command.as_deref().filter(|command| !command.is_empty()) {
            shell_calls.push(call);
            by_signature
                .entry(command_signature(command))
                .or_default()
                .push(call.duration());
        }
    }
    let total = total_or_one(&shell_calls);
    let background_count = shell_calls
        .iter()
        .filter(|call| call.run_in_background)
        .count();
    vec![
        format!(
            "\nshell commands: {}, {}; background-launched: {background_count}\n",
            shell_calls.len(),
            hours_text(total),
        ),
        markdown_table(
            &statistics_header(&["shell command (first program)", "calls"]),
            longest_first(&by_signature)
                .into_iter()
                .take(SHELL_SIGNATURE_TABLE_LIMIT)
                .map(|(name, durations)| statistics_row(name, durations, total)),
        ),
        "\nmost frequent shell commands and their floor:\n".to_owned(),
        markdown_table(
            &["shell command", "calls", "p10 s", "p50 s", "total"],
            sorted_descending(&by_signature, |durations| durations.len() as f64)
                .into_iter()
                .take(FREQUENT_SIGNATURE_TABLE_LIMIT)
                .map(|(name, durations)| frequent_signature_row(name, durations)),
        ),
    ]
}

fn frequent_signature_row(name: &str, durations: &[f64]) -> Vec<String> {
    vec![
        name.to_owned(),
        durations.len().to_string(),
        format!("{:.2}", percentile(durations, 0.1)),
        format!("{:.2}", percentile(durations, 0.5)),
        format!("{:.0}m", durations.iter().sum::<f64>() / SECONDS_PER_MINUTE),
    ]
}
