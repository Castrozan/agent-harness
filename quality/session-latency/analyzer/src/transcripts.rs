use std::fs::{DirEntry, Metadata, read_dir};
use std::io;
use std::path::{Path, PathBuf};
use std::time::UNIX_EPOCH;

use rayon::prelude::*;

use crate::claude::parse_claude_transcript;
use crate::codex::parse_codex_rollout;
use crate::timeline::{Harness, REPORTED_HARNESSES, SessionTimeline};

pub struct Transcript {
    pub harness: Harness,
    pub path: String,
    pub size: u64,
}

impl Transcript {
    pub fn parse(&self) -> io::Result<SessionTimeline> {
        match self.harness {
            Harness::Claude => parse_claude_transcript(&self.path, self.size),
            Harness::Codex => parse_codex_rollout(&self.path, self.size),
        }
    }
}

pub fn harness_root(home: &Path, harness: Harness) -> PathBuf {
    home.join(match harness {
        Harness::Claude => ".claude/projects",
        Harness::Codex => ".codex/sessions",
    })
}

pub fn is_transcript_name(name: &str) -> bool {
    name.ends_with(".jsonl") && !name.starts_with('.')
}

pub fn modified_nanoseconds(metadata: &Metadata) -> u64 {
    metadata
        .modified()
        .ok()
        .and_then(|modified| modified.duration_since(UNIX_EPOCH).ok())
        .map_or(0, |modified| modified.as_nanos() as u64)
}

pub fn find_transcripts(home: &Path, modified_after: u64) -> io::Result<Vec<Transcript>> {
    let mut transcripts = Vec::new();
    for harness in REPORTED_HARNESSES {
        transcripts.extend(transcripts_under(
            &harness_root(home, harness),
            harness,
            modified_after,
        )?);
    }
    transcripts.par_sort_unstable_by(|left, right| left.path.cmp(&right.path));
    Ok(transcripts)
}

fn transcripts_under(
    directory: &Path,
    harness: Harness,
    modified_after: u64,
) -> io::Result<Vec<Transcript>> {
    let entries = match read_dir(directory) {
        Ok(entries) => entries.collect::<io::Result<Vec<DirEntry>>>()?,
        Err(error) if error.kind() == io::ErrorKind::NotFound => return Ok(Vec::new()),
        Err(error) => return Err(error),
    };
    let found: Vec<Vec<Transcript>> = entries
        .into_par_iter()
        .map(|entry| {
            let name = entry.file_name();
            let name = name.to_string_lossy();
            if entry.file_type()?.is_dir() && !name.starts_with('.') {
                return transcripts_under(&entry.path(), harness, modified_after);
            }
            if !is_transcript_name(&name) {
                return Ok(Vec::new());
            }
            let metadata = entry.metadata()?;
            Ok(if modified_nanoseconds(&metadata) >= modified_after {
                vec![Transcript {
                    harness,
                    path: entry.path().to_string_lossy().into_owned(),
                    size: metadata.len(),
                }]
            } else {
                Vec::new()
            })
        })
        .collect::<io::Result<_>>()?;
    Ok(found.into_iter().flatten().collect())
}

pub fn load_timelines(transcripts: &[Transcript]) -> Vec<SessionTimeline> {
    transcripts
        .par_iter()
        .with_max_len(1)
        .filter_map(|transcript| transcript.parse().ok())
        .collect()
}
