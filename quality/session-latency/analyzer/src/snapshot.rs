use std::collections::BTreeMap;

use jiff::civil::Date;
use serde::Serialize;

use crate::session_index::{IndexedSession, SessionIndex};
use crate::timeline::REPORTED_HARNESSES;
use crate::wall_clock::WallClockBuckets;

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
pub struct Snapshot {
    window_days: f64,
    harnesses: Vec<HarnessDays>,
}

#[derive(Serialize)]
struct HarnessDays {
    harness: &'static str,
    days: Vec<DayTotals>,
}

#[derive(Serialize)]
#[serde(rename_all = "camelCase")]
struct DayTotals {
    day: Date,
    session_count: usize,
    active_seconds: f64,
    model_seconds: f64,
    tool_blocked_seconds: f64,
    delegation_seconds: f64,
    harness_gap_seconds: f64,
}

pub fn build_snapshot(
    index: &SessionIndex,
    window_days: f64,
    modified_after: u64,
    earliest_day: Date,
) -> Snapshot {
    Snapshot {
        window_days,
        harnesses: REPORTED_HARNESSES
            .into_iter()
            .map(|harness| HarnessDays {
                harness: harness.name(),
                days: day_totals(
                    index
                        .sessions(harness)
                        .into_iter()
                        .filter(|session| session.modified >= modified_after),
                    earliest_day,
                ),
            })
            .collect(),
    }
}

fn day_totals<'a>(
    sessions: impl Iterator<Item = &'a IndexedSession>,
    earliest_day: Date,
) -> Vec<DayTotals> {
    let mut totals: BTreeMap<Date, (usize, WallClockBuckets)> = BTreeMap::new();
    for (&day, &buckets) in sessions.filter_map(|session| session.days.as_ref()).flatten() {
        if buckets.active() != 0.0 && day >= earliest_day {
            let (session_count, total) = totals.entry(day).or_default();
            *session_count += 1;
            *total += buckets;
        }
    }
    totals
        .into_iter()
        .map(|(day, (session_count, total))| DayTotals {
            day,
            session_count,
            active_seconds: rounded(total.active()),
            model_seconds: rounded(total.model),
            tool_blocked_seconds: rounded(total.tool),
            delegation_seconds: rounded(total.delegation),
            harness_gap_seconds: rounded(total.harness_gap),
        })
        .collect()
}

fn rounded(seconds: f64) -> f64 {
    (seconds * 10.0).round() / 10.0
}
