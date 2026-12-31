mod claude_model;
mod codex_model;
mod format;
mod tools;

use std::collections::BTreeMap;

use jiff::civil::Date;
use jiff::tz::TimeZone;

use crate::report::format::{NO_SESSIONS_LINE, hours_text, markdown_table, share_text};
use crate::timeline::{Harness, REPORTED_HARNESSES, SessionTimeline};
use crate::wall_clock::{WallClockBuckets, session_buckets, session_buckets_by_day};

pub fn build_report(timelines: &[SessionTimeline]) -> String {
    REPORTED_HARNESSES
        .into_iter()
        .flat_map(|harness| harness_report(harness, timelines))
        .collect::<Vec<_>>()
        .join("\n")
}

fn harness_report(harness: Harness, timelines: &[SessionTimeline]) -> Vec<String> {
    let harness_timelines = timelines_for(harness, timelines);
    let main_timelines = main_timelines_of(&harness_timelines);
    let heading = format!(
        "\n## {}: {} sessions, {} subagent transcripts\n",
        harness.name(),
        main_timelines.len(),
        harness_timelines.len() - main_timelines.len()
    );
    if harness_timelines.is_empty() {
        return vec![heading, NO_SESSIONS_LINE.to_owned()];
    }
    let mut sections = vec![heading, wall_clock_table(&main_timelines)];
    sections.extend(match harness {
        Harness::Claude => claude_model::report(&harness_timelines, &main_timelines),
        Harness::Codex => codex_model::report(&harness_timelines),
    });
    sections.extend(tools::report(&harness_timelines));
    sections
}

fn timelines_for(harness: Harness, timelines: &[SessionTimeline]) -> Vec<&SessionTimeline> {
    timelines
        .iter()
        .filter(|timeline| timeline.harness == harness)
        .collect()
}

fn main_timelines_of<'a>(timelines: &[&'a SessionTimeline]) -> Vec<&'a SessionTimeline> {
    timelines
        .iter()
        .copied()
        .filter(|timeline| !timeline.is_sidechain)
        .collect()
}

fn wall_clock_table(main_timelines: &[&SessionTimeline]) -> String {
    let mut buckets = WallClockBuckets::default();
    for timeline in main_timelines {
        buckets += session_buckets(timeline);
    }
    let active = buckets.active();
    if active == 0.0 {
        return NO_SESSIONS_LINE.to_owned();
    }
    let mut rows: Vec<Vec<String>> = [
        ("model", buckets.model),
        ("tool", buckets.tool),
        ("harness_gap", buckets.harness_gap),
        ("(of tool: subagent/workflow waits)", buckets.delegation),
    ]
    .into_iter()
    .map(|(name, seconds)| {
        vec![name.to_owned(), hours_text(seconds), share_text(seconds, active)]
    })
    .collect();
    rows.push(vec![
        "human_or_idle (excluded)".to_owned(),
        hours_text(buckets.human_or_idle),
        "-".to_owned(),
    ]);
    markdown_table(
        &["wall-clock bucket (main sessions)", "time", "share of active"],
        rows,
    )
}

pub fn build_daily_trend(
    timelines: &[SessionTimeline],
    earliest_day: Date,
    zone: &TimeZone,
) -> String {
    REPORTED_HARNESSES
        .into_iter()
        .flat_map(|harness| {
            let main_timelines = main_timelines_of(&timelines_for(harness, timelines));
            [
                format!("\n## {}: share of active time by day\n", harness.name()),
                daily_trend_table(&main_timelines, earliest_day, zone),
            ]
        })
        .collect::<Vec<_>>()
        .join("\n")
}

fn daily_trend_table(
    main_timelines: &[&SessionTimeline],
    earliest_day: Date,
    zone: &TimeZone,
) -> String {
    let mut by_day: BTreeMap<Date, (usize, WallClockBuckets)> = BTreeMap::new();
    for timeline in main_timelines {
        for (day, buckets) in session_buckets_by_day(timeline, zone) {
            if buckets.active() != 0.0 && day >= earliest_day {
                let (session_count, total) = by_day.entry(day).or_default();
                *session_count += 1;
                *total += buckets;
            }
        }
    }
    if by_day.is_empty() {
        return NO_SESSIONS_LINE.to_owned();
    }
    let rows = by_day.into_iter().map(|(day, (session_count, total))| {
        let active = total.active();
        vec![
            day.to_string(),
            session_count.to_string(),
            hours_text(active),
            share_text(total.model, active),
            share_text(total.tool, active),
            share_text(total.delegation, active),
            share_text(total.harness_gap, active),
        ]
    });
    markdown_table(
        &[
            "day",
            "sessions",
            "active",
            "model",
            "tool-blocked",
            "of which subagent waits",
            "harness gap",
        ],
        rows,
    )
}
