use std::collections::BTreeMap;
use std::ops::AddAssign;

use jiff::civil::Date;
use jiff::tz::TimeZone;
use jiff::{Timestamp, ToSpan};
use serde::{Deserialize, Serialize};

use crate::intervals::{Interval, subtract_union, total_length, union_of};
use crate::timeline::SessionTimeline;

const DELEGATING_TOOL_NAMES: [&str; 3] = ["Agent", "Task", "Workflow"];
const MAXIMUM_HARNESS_GAP_SECONDS: f64 = 30.0;
const PROMPT_GRACE_SECONDS: f64 = 0.5;

#[derive(Clone, Copy, Default, Serialize, Deserialize)]
pub struct WallClockBuckets {
    pub model: f64,
    pub tool: f64,
    pub harness_gap: f64,
    pub delegation: f64,
    pub human_or_idle: f64,
}

impl WallClockBuckets {
    pub fn active(&self) -> f64 {
        self.model + self.tool + self.harness_gap
    }
}

impl AddAssign for WallClockBuckets {
    fn add_assign(&mut self, other: Self) {
        self.model += other.model;
        self.tool += other.tool;
        self.harness_gap += other.harness_gap;
        self.delegation += other.delegation;
        self.human_or_idle += other.human_or_idle;
    }
}

pub type BucketsByDay = BTreeMap<Date, WallClockBuckets>;

struct SessionActivity {
    model: Vec<Interval>,
    tool: Vec<Interval>,
    harness_gap: Vec<Interval>,
    delegation: Vec<Interval>,
    human_or_idle: Vec<Interval>,
}

fn session_activity(timeline: &SessionTimeline) -> SessionActivity {
    let model = union_of(model_intervals(timeline));
    let tool = subtract_union(&union_of(tool_intervals(timeline, |_| true)), &model);
    let delegation = subtract_union(
        &union_of(tool_intervals(timeline, |name| {
            DELEGATING_TOOL_NAMES.contains(&name)
        })),
        &model,
    );
    let busy = union_of(model.iter().chain(&tool).copied().collect());
    let (harness_gap, human_or_idle) = classified_gaps(&busy, &timeline.prompt_times);
    SessionActivity { model, tool, harness_gap, delegation, human_or_idle }
}

fn model_intervals(timeline: &SessionTimeline) -> Vec<Interval> {
    let requests = timeline
        .model_requests
        .iter()
        .map(|request| Interval { start: request.start, end: request.end });
    let items = timeline
        .codex_model_items
        .iter()
        .map(|item| Interval { start: item.start, end: item.end });
    requests
        .chain(items)
        .filter(|interval| interval.end > interval.start)
        .collect()
}

fn tool_intervals(timeline: &SessionTimeline, accepts: impl Fn(&str) -> bool) -> Vec<Interval> {
    timeline
        .tool_calls
        .iter()
        .filter(|call| call.end > call.start && accepts(call.name.as_deref().unwrap_or_default()))
        .map(|call| Interval { start: call.start, end: call.end })
        .collect()
}

fn classified_gaps(busy: &[Interval], prompt_times: &[f64]) -> (Vec<Interval>, Vec<Interval>) {
    let gaps = busy.windows(2).map(|pair| Interval {
        start: pair[0].end,
        end: pair[1].start,
    });
    gaps.partition(|gap| {
        let prompted = prompt_times
            .iter()
            .any(|&time| gap.start < time && time <= gap.end + PROMPT_GRACE_SECONDS);
        !prompted && gap.length() <= MAXIMUM_HARNESS_GAP_SECONDS
    })
}

pub fn session_buckets(timeline: &SessionTimeline) -> WallClockBuckets {
    let activity = session_activity(timeline);
    WallClockBuckets {
        model: total_length(&activity.model),
        tool: total_length(&activity.tool),
        harness_gap: total_length(&activity.harness_gap),
        delegation: total_length(&activity.delegation),
        human_or_idle: total_length(&activity.human_or_idle),
    }
}

pub fn session_buckets_by_day(timeline: &SessionTimeline, zone: &TimeZone) -> BucketsByDay {
    let activity = session_activity(timeline);
    let mut by_day = BucketsByDay::new();
    let mut add = |intervals: &[Interval], bucket: fn(&mut WallClockBuckets) -> &mut f64| {
        for interval in intervals {
            for (day, seconds) in day_slices(interval, zone) {
                *bucket(by_day.entry(day).or_default()) += seconds;
            }
        }
    };
    add(&activity.model, |buckets| &mut buckets.model);
    add(&activity.tool, |buckets| &mut buckets.tool);
    add(&activity.harness_gap, |buckets| &mut buckets.harness_gap);
    add(&activity.delegation, |buckets| &mut buckets.delegation);
    by_day
}

fn day_slices(interval: &Interval, zone: &TimeZone) -> Vec<(Date, f64)> {
    let mut slices = Vec::with_capacity(1);
    let mut cursor = interval.start;
    while cursor < interval.end {
        let day = day_of(cursor, zone);
        let slice_end = interval.end.min(start_of_next_day(day, zone));
        slices.push((day, slice_end - cursor));
        cursor = slice_end;
    }
    slices
}

pub fn day_of(epoch_seconds: f64, zone: &TimeZone) -> Date {
    let timestamp = Timestamp::from_microsecond((epoch_seconds * 1e6).round() as i64)
        .expect("transcript timestamps fit the calendar");
    zone.to_datetime(timestamp).date()
}

fn start_of_next_day(day: Date, zone: &TimeZone) -> f64 {
    let next_day = day.checked_add(1.day()).expect("a next day exists");
    let midnight = next_day
        .to_zoned(zone.clone())
        .expect("midnight resolves in the local time zone");
    midnight.timestamp().as_microsecond() as f64 / 1e6
}
