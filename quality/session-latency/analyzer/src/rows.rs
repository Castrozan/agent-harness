use std::fs::File;
use std::io;
use std::path::Path;

use memchr::memchr;
use memmap2::Mmap;
use rayon::prelude::*;

const CHUNK_BYTES: usize = 4 << 20;

pub fn epoch_seconds(iso_text: &str) -> Option<f64> {
    let timestamp: jiff::Timestamp = iso_text.parse().ok()?;
    Some(timestamp.as_microsecond() as f64 / 1e6)
}

pub fn read_rows<Row: Send>(
    path: &Path,
    size: u64,
    parse_line: impl Fn(&[u8]) -> Option<Row> + Sync,
) -> io::Result<Vec<Row>> {
    let file = File::open(path)?;
    let mapped = unsafe { Mmap::map(&file)? };
    let text = &mapped[..mapped.len().min(size as usize)];
    let chunk_rows: Vec<Vec<Row>> = (0..text.len().div_ceil(CHUNK_BYTES))
        .into_par_iter()
        .map(|index| rows_starting_within(text, index * CHUNK_BYTES, &parse_line))
        .collect();
    Ok(chunk_rows.into_iter().flatten().collect())
}

fn rows_starting_within<Row>(
    text: &[u8],
    chunk_start: usize,
    parse_line: &impl Fn(&[u8]) -> Option<Row>,
) -> Vec<Row> {
    let chunk_end = text.len().min(chunk_start + CHUNK_BYTES);
    let mut line_start = match chunk_start {
        0 => 0,
        _ => line_end_from(&text[..chunk_end], chunk_start - 1) + 1,
    };
    let mut rows = Vec::new();
    while line_start < chunk_end {
        let line_end = line_end_from(text, line_start);
        rows.extend(parse_line(&text[line_start..line_end]));
        line_start = line_end + 1;
    }
    rows
}

fn line_end_from(text: &[u8], position: usize) -> usize {
    memchr(b'\n', &text[position..]).map_or(text.len(), |offset| position + offset)
}
