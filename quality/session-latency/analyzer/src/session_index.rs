use std::collections::BTreeMap;
use std::fs::{Metadata, metadata, read_dir};
use std::path::{Path, PathBuf};
use std::{env, fs, io, process};

use jiff::tz::TimeZone;
use rayon::prelude::*;
use serde::{Deserialize, Serialize};

use crate::timeline::{Harness, REPORTED_HARNESSES};
use crate::transcripts::{Transcript, harness_root, is_transcript_name, modified_nanoseconds};
use crate::wall_clock::{BucketsByDay, session_buckets_by_day};

#[derive(Default, Serialize, Deserialize)]
pub struct SessionIndex {
    analyzer: String,
    time_zone: String,
    roots: Vec<IndexedDirectory>,
}

#[derive(Default, Serialize, Deserialize)]
struct IndexedDirectory {
    modified: u64,
    sessions: BTreeMap<String, IndexedSession>,
    directories: BTreeMap<String, IndexedDirectory>,
}

#[derive(Serialize, Deserialize)]
pub struct IndexedSession {
    size: u64,
    pub modified: u64,
    pub days: Option<BucketsByDay>,
}

struct Refresh<'a> {
    harness: Harness,
    modified_after: u64,
    zone: &'a TimeZone,
}

impl SessionIndex {
    pub fn refresh(home: &Path, modified_after: u64, zone: &TimeZone) -> io::Result<Self> {
        let path = index_path(home);
        let analyzer = analyzer_identity()?;
        let time_zone = zone.iana_name().unwrap_or_default().to_owned();
        let mut previous = read_index(&path);
        if previous.analyzer != analyzer || previous.time_zone != time_zone || time_zone.is_empty()
        {
            previous.roots.clear();
        }
        previous
            .roots
            .resize_with(REPORTED_HARNESSES.len(), IndexedDirectory::default);
        let roots = REPORTED_HARNESSES
            .into_iter()
            .zip(previous.roots)
            .map(|(harness, root)| {
                let refresh = Refresh { harness, modified_after, zone };
                refresh.directory(&harness_root(home, harness), root, session_depth(harness))
            })
            .collect::<io::Result<_>>()?;
        let index = SessionIndex { analyzer, time_zone, roots };
        write_index(&path, &index)?;
        Ok(index)
    }

    pub fn sessions(&self, harness: Harness) -> Vec<&IndexedSession> {
        let mut sessions = Vec::new();
        for (reported, root) in REPORTED_HARNESSES.iter().zip(&self.roots) {
            if *reported == harness {
                root.collect_sessions(&mut sessions);
            }
        }
        sessions
    }
}

fn session_depth(harness: Harness) -> usize {
    match harness {
        Harness::Claude => 1,
        Harness::Codex => usize::MAX,
    }
}

impl IndexedDirectory {
    fn collect_sessions<'a>(&'a self, sessions: &mut Vec<&'a IndexedSession>) {
        sessions.extend(self.sessions.values());
        for directory in self.directories.values() {
            directory.collect_sessions(sessions);
        }
    }
}

impl Refresh<'_> {
    fn directory(
        &self,
        path: &Path,
        mut previous: IndexedDirectory,
        depth: usize,
    ) -> io::Result<IndexedDirectory> {
        let Some(found) = existing_metadata(path)? else {
            return Ok(IndexedDirectory::default());
        };
        let modified = modified_nanoseconds(&found);
        let names = if previous.modified == modified {
            EntryNames {
                sessions: previous.sessions.keys().cloned().collect(),
                directories: previous.directories.keys().cloned().collect(),
            }
        } else {
            entry_names(path, depth > 0)?
        };
        let known_sessions: Vec<_> = names
            .sessions
            .into_iter()
            .map(|name| {
                let known = previous.sessions.remove(&name);
                (name, known)
            })
            .collect();
        let known_directories: Vec<_> = names
            .directories
            .into_iter()
            .map(|name| {
                let known = previous.directories.remove(&name).unwrap_or_default();
                (name, known)
            })
            .collect();
        let sessions = known_sessions
            .into_par_iter()
            .filter_map(|(name, known)| {
                self.session(&path.join(&name), known)
                    .map(|session| session.map(|session| (name, session)))
                    .transpose()
            })
            .collect::<io::Result<_>>()?;
        let directories = known_directories
            .into_par_iter()
            .map(|(name, known)| {
                let directory = self.directory(&path.join(&name), known, depth - 1)?;
                Ok((name, directory))
            })
            .collect::<io::Result<_>>()?;
        Ok(IndexedDirectory { modified, sessions, directories })
    }

    fn session(
        &self,
        path: &Path,
        known: Option<IndexedSession>,
    ) -> io::Result<Option<IndexedSession>> {
        let Some(found) = existing_metadata(path)? else {
            return Ok(None);
        };
        let size = found.len();
        let modified = modified_nanoseconds(&found);
        if let Some(known) = known
            && known.size == size
            && known.modified == modified
            && (known.days.is_some() || modified < self.modified_after)
        {
            return Ok(Some(known));
        }
        let days = if modified >= self.modified_after {
            Some(self.analyzed_days(path, size)?)
        } else {
            None
        };
        Ok(Some(IndexedSession { size, modified, days }))
    }

    fn analyzed_days(&self, path: &Path, size: u64) -> io::Result<BucketsByDay> {
        let transcript = Transcript {
            harness: self.harness,
            path: path.to_string_lossy().into_owned(),
            size,
        };
        let timeline = transcript.parse()?;
        Ok(if timeline.is_sidechain {
            BucketsByDay::new()
        } else {
            session_buckets_by_day(&timeline, self.zone)
        })
    }
}

struct EntryNames {
    sessions: Vec<String>,
    directories: Vec<String>,
}

fn entry_names(directory: &Path, with_directories: bool) -> io::Result<EntryNames> {
    let mut names = EntryNames { sessions: Vec::new(), directories: Vec::new() };
    for entry in read_dir(directory)? {
        let entry = entry?;
        let name = entry.file_name().to_string_lossy().into_owned();
        if is_transcript_name(&name) {
            names.sessions.push(name);
        } else if with_directories && !name.starts_with('.') && entry.file_type()?.is_dir() {
            names.directories.push(name);
        }
    }
    Ok(names)
}

fn existing_metadata(path: &Path) -> io::Result<Option<Metadata>> {
    match metadata(path) {
        Ok(found) => Ok(Some(found)),
        Err(error) if error.kind() == io::ErrorKind::NotFound => Ok(None),
        Err(error) => Err(error),
    }
}

fn index_path(home: &Path) -> PathBuf {
    env::var_os("XDG_CACHE_HOME")
        .map_or_else(|| home.join(".cache"), PathBuf::from)
        .join("session-latency/index")
}

fn analyzer_identity() -> io::Result<String> {
    let executable = env::current_exe()?.canonicalize()?;
    let found = executable.metadata()?;
    Ok(format!(
        "{} {} {}",
        executable.display(),
        found.len(),
        modified_nanoseconds(&found)
    ))
}

fn read_index(path: &Path) -> SessionIndex {
    fs::read(path)
        .ok()
        .and_then(|bytes| postcard::from_bytes(&bytes).ok())
        .unwrap_or_default()
}

fn write_index(path: &Path, index: &SessionIndex) -> io::Result<()> {
    let directory = path.parent().expect("the index path has a directory");
    fs::create_dir_all(directory)?;
    let partial = directory.join(format!("index.{}.partial", process::id()));
    let bytes = postcard::to_stdvec(index).map_err(io::Error::other)?;
    fs::write(&partial, bytes)?;
    fs::rename(&partial, path)
}
