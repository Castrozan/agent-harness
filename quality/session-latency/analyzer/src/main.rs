mod claude;
mod codex;
mod command_signature;
mod intervals;
mod report;
mod rows;
mod session_index;
mod snapshot;
mod timeline;
mod transcripts;
mod wall_clock;

use std::error::Error;
use std::fs::File;
use std::io::BufWriter;
use std::path::PathBuf;
use std::time::{SystemTime, UNIX_EPOCH};

use clap::Parser;
use jiff::tz::TimeZone;

use crate::session_index::SessionIndex;
use crate::snapshot::build_snapshot;
use crate::transcripts::{find_transcripts, load_timelines};

const SECONDS_PER_DAY: f64 = 86400.0;

#[derive(Parser)]
#[command(about = "Report where Claude Code and Codex session time goes.")]
struct Arguments {
    #[arg(
        long,
        default_value_t = 14.0,
        help = "include transcripts modified within this many days"
    )]
    days: f64,
    #[arg(long, help = "write the parsed session timelines as JSON to this path")]
    parsed_output: Option<PathBuf>,
    #[arg(long, help = "print only the per-day share of active time, one row per day")]
    trend: bool,
    #[arg(
        long,
        conflicts_with_all = ["trend", "parsed_output"],
        help = "print the per-day seconds of each harness as JSON"
    )]
    snapshot: bool,
}

fn main() -> Result<(), Box<dyn Error>> {
    let arguments = Arguments::parse();
    let home = std::env::home_dir().ok_or("no home directory")?;
    let zone = TimeZone::system();
    let now = SystemTime::now().duration_since(UNIX_EPOCH)?.as_secs_f64();
    let window_start = now - arguments.days * SECONDS_PER_DAY;
    let earliest_day = wall_clock::day_of(window_start, &zone);
    let modified_after = (window_start * 1e9) as u64;
    if arguments.snapshot {
        let index = SessionIndex::refresh(&home, modified_after, &zone)?;
        let snapshot = build_snapshot(&index, arguments.days, modified_after, earliest_day);
        println!("{}", serde_json::to_string(&snapshot)?);
        return Ok(());
    }
    let transcripts = find_transcripts(&home, modified_after)?;
    eprintln!(
        "files: {} modified in last {} days",
        transcripts.len(),
        arguments.days
    );
    let timelines = load_timelines(&transcripts);
    if let Some(path) = arguments.parsed_output {
        serde_json::to_writer(BufWriter::new(File::create(path)?), &timelines)?;
    }
    if arguments.trend {
        println!("{}", report::build_daily_trend(&timelines, earliest_day, &zone));
    } else {
        println!("{}", report::build_report(&timelines));
    }
    Ok(())
}
