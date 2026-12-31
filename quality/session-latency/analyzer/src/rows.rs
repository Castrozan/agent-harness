use std::cell::RefCell;
use std::fs::File;
use std::io;
use std::os::unix::fs::FileExt;
use std::path::Path;

use memchr::{memchr, memchr_iter};
use rayon::prelude::*;

const CHUNK_BYTES: u64 = 4 << 20;
const EXTENSION_BYTES: u64 = 256 << 10;

pub fn epoch_seconds(iso_text: &str) -> Option<f64> {
    let timestamp: jiff::Timestamp = iso_text.parse().ok()?;
    Some(timestamp.as_microsecond() as f64 / 1e6)
}

#[derive(Default)]
struct ReadBuffer {
    bytes: Vec<u8>,
    filled: usize,
}

impl ReadBuffer {
    fn contents(&self) -> &[u8] {
        &self.bytes[..self.filled]
    }

    fn append_range(&mut self, file: &File, start: u64, end: u64) -> io::Result<usize> {
        let filled_before = self.filled;
        let wanted = filled_before + (end - start) as usize;
        if self.bytes.len() < wanted {
            self.bytes.resize(wanted, 0);
        }
        while self.filled < wanted {
            let position = start + (self.filled - filled_before) as u64;
            let read = file.read_at(&mut self.bytes[self.filled..wanted], position)?;
            if read == 0 {
                break;
            }
            self.filled += read;
        }
        Ok(self.filled - filled_before)
    }

    fn complete_last_line(&mut self, file: &File, end: u64) -> io::Result<()> {
        let mut position = end;
        while self.contents().last() != Some(&b'\n') {
            let filled_before = self.filled;
            let read = self.append_range(file, position, position + EXTENSION_BYTES)?;
            if read == 0 {
                return Ok(());
            }
            position += read as u64;
            if let Some(newline) = memchr(b'\n', &self.contents()[filled_before..]) {
                self.filled = filled_before + newline + 1;
            }
        }
        Ok(())
    }
}

thread_local! {
    static READ_BUFFER: RefCell<ReadBuffer> = RefCell::default();
}

pub fn read_rows<Row: Send>(
    path: &Path,
    size: u64,
    parse_line: impl Fn(&[u8]) -> Option<Row> + Sync,
) -> io::Result<Vec<Row>> {
    let file = File::open(path)?;
    let chunk_rows: Vec<Vec<Row>> = (0..size.div_ceil(CHUNK_BYTES))
        .into_par_iter()
        .map(|index| {
            let start = index * CHUNK_BYTES;
            let end = size.min(start + CHUNK_BYTES);
            READ_BUFFER.with_borrow_mut(|buffer| {
                rows_starting_within(&file, start, end, buffer, &parse_line)
            })
        })
        .collect::<io::Result<_>>()?;
    Ok(chunk_rows.into_iter().flatten().collect())
}

fn rows_starting_within<Row>(
    file: &File,
    start: u64,
    end: u64,
    buffer: &mut ReadBuffer,
    parse_line: &impl Fn(&[u8]) -> Option<Row>,
) -> io::Result<Vec<Row>> {
    buffer.filled = 0;
    buffer.append_range(file, start.saturating_sub(1), end)?;
    let first_line = if start == 0 {
        0
    } else {
        match memchr(b'\n', buffer.contents()) {
            Some(newline) if newline + 1 < buffer.filled => newline + 1,
            _ => return Ok(Vec::new()),
        }
    };
    buffer.complete_last_line(file, end)?;
    let lines = &buffer.contents()[first_line..];
    let mut rows = Vec::new();
    let mut line_start = 0;
    for newline in memchr_iter(b'\n', lines) {
        rows.extend(parse_line(&lines[line_start..newline]));
        line_start = newline + 1;
    }
    rows.extend(parse_line(&lines[line_start..]));
    Ok(rows)
}
