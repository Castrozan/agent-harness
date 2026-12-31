#[derive(Clone, Copy)]
pub struct Interval {
    pub start: f64,
    pub end: f64,
}

impl Interval {
    pub fn length(&self) -> f64 {
        self.end - self.start
    }
}

pub fn union_of(mut intervals: Vec<Interval>) -> Vec<Interval> {
    intervals.sort_by(|left, right| {
        left.start
            .total_cmp(&right.start)
            .then(left.end.total_cmp(&right.end))
    });
    let mut merged: Vec<Interval> = Vec::with_capacity(intervals.len());
    for interval in intervals {
        match merged.last_mut() {
            Some(last) if interval.start <= last.end => last.end = last.end.max(interval.end),
            _ => merged.push(interval),
        }
    }
    merged
}

pub fn subtract_union(minuend: &[Interval], covering_union: &[Interval]) -> Vec<Interval> {
    let mut remainder = Vec::new();
    for interval in minuend {
        let first_cover = covering_union.partition_point(|cover| cover.end <= interval.start);
        let mut cursor = interval.start;
        for cover in covering_union[first_cover..]
            .iter()
            .take_while(|cover| cover.start < interval.end)
        {
            if cover.start > cursor {
                remainder.push(Interval { start: cursor, end: cover.start });
            }
            cursor = cursor.max(cover.end);
        }
        if cursor < interval.end {
            remainder.push(Interval { start: cursor, end: interval.end });
        }
    }
    remainder
}

pub fn total_length(intervals: &[Interval]) -> f64 {
    intervals.iter().map(Interval::length).sum()
}
