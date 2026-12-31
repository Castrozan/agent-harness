use crate::report::format::{
    DurationsByName, NO_SESSIONS_LINE, SECONDS_PER_HOUR, markdown_table, percentile,
    statistics_header, statistics_row,
};
use crate::timeline::{SessionTimeline, WallTimeSample};

pub fn report(timelines: &[&SessionTimeline]) -> Vec<String> {
    let mut sections = vec![model_item_table(timelines)];
    sections.extend(wall_time_validation(timelines));
    sections
}

fn model_item_table(timelines: &[&SessionTimeline]) -> String {
    let mut by_kind = DurationsByName::new();
    for item in timelines
        .iter()
        .flat_map(|timeline| &timeline.codex_model_items)
    {
        by_kind.entry(&item.kind).or_default().push(item.duration());
    }
    let whole: f64 = by_kind.values().flatten().sum();
    if whole == 0.0 {
        return NO_SESSIONS_LINE.to_owned();
    }
    markdown_table(
        &statistics_header(&["model item (gap since previous event)", "n"]),
        by_kind
            .iter()
            .map(|(kind, durations)| statistics_row(kind, durations, whole)),
    )
}

fn wall_time_validation(timelines: &[&SessionTimeline]) -> Option<String> {
    let samples: Vec<&WallTimeSample> = timelines
        .iter()
        .flat_map(|timeline| &timeline.wall_time_samples)
        .collect();
    if samples.is_empty() {
        return None;
    }
    let differences: Vec<f64> = samples
        .iter()
        .map(|sample| sample.derived_seconds - sample.reported_seconds)
        .collect();
    let derived: f64 = samples.iter().map(|sample| sample.derived_seconds).sum();
    let reported: f64 = samples.iter().map(|sample| sample.reported_seconds).sum();
    Some(format!(
        "\nvalidation vs Codex-reported wall time: {} calls, timestamp-derived minus reported: \
         p50={:.2}s p90={:.2}s; sum derived={:.2}h reported={:.2}h",
        samples.len(),
        percentile(&differences, 0.5),
        percentile(&differences, 0.9),
        derived / SECONDS_PER_HOUR,
        reported / SECONDS_PER_HOUR,
    ))
}
