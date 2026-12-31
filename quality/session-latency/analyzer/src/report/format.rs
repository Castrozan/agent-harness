use indexmap::IndexMap;

pub const SECONDS_PER_HOUR: f64 = 3600.0;
pub const NO_SESSIONS_LINE: &str = "no sessions";

pub type DurationsByName<'a> = IndexMap<&'a str, Vec<f64>>;

pub fn name_text(name: &Option<String>) -> &str {
    name.as_deref().unwrap_or("None")
}

pub fn percentile(values: &[f64], quantile: f64) -> f64 {
    if values.is_empty() {
        return 0.0;
    }
    let mut ordered = values.to_vec();
    ordered.sort_by(f64::total_cmp);
    ordered[(ordered.len() - 1).min((quantile * ordered.len() as f64) as usize)]
}

pub fn hours_text(seconds: f64) -> String {
    format!("{:.1}h", seconds / SECONDS_PER_HOUR)
}

pub fn share_text(part: f64, whole: f64) -> String {
    format!("{:.1}%", 100.0 * part / whole)
}

pub fn markdown_table(header: &[&str], rows: impl IntoIterator<Item = Vec<String>>) -> String {
    let mut lines = vec![
        format!("| {} |", header.join(" | ")),
        format!("|{}", "---|".repeat(header.len())),
    ];
    lines.extend(rows.into_iter().map(|row| format!("| {} |", row.join(" | "))));
    lines.join("\n")
}

pub fn statistics_header<'a>(leading: &[&'a str]) -> Vec<&'a str> {
    [leading, &["time", "share", "p50 s", "p90 s", "p99 s", "max s"]].concat()
}

pub fn statistics_row(name: &str, durations: &[f64], total_duration: f64) -> Vec<String> {
    let sum = durations.iter().sum();
    vec![
        name.to_owned(),
        durations.len().to_string(),
        hours_text(sum),
        share_text(sum, total_duration),
        format!("{:.2}", percentile(durations, 0.5)),
        format!("{:.1}", percentile(durations, 0.9)),
        format!("{:.0}", percentile(durations, 0.99)),
        format!("{:.0}", durations.iter().copied().fold(0.0, f64::max)),
    ]
}
