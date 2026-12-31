use std::sync::LazyLock;

use regex::Regex;

const SUBCOMMAND_PROGRAMS: &[&str] = &[
    "a2a",
    "agenix",
    "agent-evals",
    "archon",
    "bun",
    "canon",
    "cargo",
    "devenv",
    "docker",
    "dotfiles-evals",
    "dotfiles-session",
    "gh",
    "git",
    "glab",
    "go",
    "gradle",
    "herdr",
    "journalctl",
    "kubectl",
    "make",
    "mvn",
    "nix",
    "node",
    "npm",
    "orchestrator",
    "pnpm",
    "podman",
    "python",
    "python3",
    "sqlite3",
    "ssh",
    "systemctl",
    "tmux",
    "uv",
];
const LAUNCH_WRAPPERS: &[&str] = &[
    "command",
    "env",
    "exec",
    "nice",
    "nohup",
    "setsid",
    "stdbuf",
    "sudo",
    "time",
    "timeout",
    "xargs",
];
const SCRIPT_INTERPRETERS: &[&str] = &["python3", "python", "node", "bun"];
const INLINE_CODE_FLAGS: &[&str] = &["-c", "-m", "-e", "-"];
const VALUE_OPTION_PROGRAMS: &[&str] = &["git", "gh", "glab"];
const VALUE_OPTIONS: &[&str] = &["-C", "-c", "--git-dir", "--work-tree", "-R", "-n", "--repo"];
const SHELL_CONSTRUCT_PROGRAMS: &[&str] =
    &["for", "while", "if", "until", "{", "(", "[", "[[", "case"];
const MAXIMUM_LEADING_STATEMENTS: usize = 8;
const MAXIMUM_SUBCOMMAND_LENGTH: usize = 30;
const MAXIMUM_PROGRAM_LENGTH: usize = 40;

static LEADING_STATEMENT_PATTERN: LazyLock<Regex> = LazyLock::new(|| {
    Regex::new(concat!(
        r"^\s*(?:(?:cd|pushd|export|set|source|\.)\s[^;&|\n]*|[A-Za-z_][A-Za-z0-9_]*=",
        r#"(?:"[^"]*"|'[^']*'|\$\([^()]*\)|[^;&|\s])*"#,
        r")\s*(?:&&|;|\n)\s*"
    ))
    .unwrap()
});
static COMMAND_SEPARATOR_PATTERN: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"\s*(?:&&|\|\||;|\||\n)\s*").unwrap());
static LAUNCH_PREFIX_PATTERN: LazyLock<Regex> =
    LazyLock::new(|| Regex::new(r"^(?:[A-Za-z_][A-Za-z0-9_]*=|-|\d+[smh]?$)").unwrap());

pub fn command_signature(command: &str) -> String {
    let tokens = tokenize(first_simple_command(command));
    let mut launched = tokens
        .iter()
        .map(String::as_str)
        .skip_while(|token| is_launch_prefix(token));
    match launched.next() {
        None => "(empty)".to_owned(),
        Some(program) => {
            let program = program.rsplit('/').next().unwrap_or_default();
            program_signature(program, &launched.collect::<Vec<_>>())
        }
    }
}

fn program_signature(program: &str, arguments: &[&str]) -> String {
    if SHELL_CONSTRUCT_PROGRAMS.contains(&program) {
        return "(shell-loop)".to_owned();
    }
    SUBCOMMAND_PROGRAMS
        .contains(&program)
        .then(|| subcommand_signature(program, arguments))
        .flatten()
        .unwrap_or_else(|| program.chars().take(MAXIMUM_PROGRAM_LENGTH).collect())
}

fn first_simple_command(command: &str) -> &str {
    let mut remaining = command.trim();
    for _ in 0..MAXIMUM_LEADING_STATEMENTS {
        match LEADING_STATEMENT_PATTERN.find(remaining) {
            Some(leading) => remaining = &remaining[leading.end()..],
            None => break,
        }
    }
    match COMMAND_SEPARATOR_PATTERN.find(remaining) {
        Some(separator) => &remaining[..separator.start()],
        None => remaining,
    }
}

fn is_launch_prefix(token: &str) -> bool {
    LAUNCH_WRAPPERS.contains(&token) || LAUNCH_PREFIX_PATTERN.is_match(token)
}

fn subcommand_signature(program: &str, arguments: &[&str]) -> Option<String> {
    if SCRIPT_INTERPRETERS.contains(&program) {
        let first = arguments.first()?;
        return Some(if INLINE_CODE_FLAGS.contains(first) {
            format!("{program} {first}")
        } else {
            format!("{program} script")
        });
    }
    let subcommand = first_positional_argument(program, arguments)?;
    if subcommand.contains('/') || subcommand.chars().count() >= MAXIMUM_SUBCOMMAND_LENGTH {
        return Some(program.to_owned());
    }
    Some(format!("{program} {subcommand}"))
}

fn first_positional_argument<'a>(program: &str, arguments: &[&'a str]) -> Option<&'a str> {
    let mut remaining = arguments.iter();
    while let Some(argument) = remaining.next() {
        if VALUE_OPTIONS.contains(argument) && VALUE_OPTION_PROGRAMS.contains(&program) {
            remaining.next();
        } else if !argument.starts_with('-') {
            return Some(argument);
        }
    }
    None
}

fn tokenize(simple_command: &str) -> Vec<String> {
    shell_words(simple_command)
        .unwrap_or_else(|| simple_command.split_whitespace().map(str::to_owned).collect())
}

fn shell_words(text: &str) -> Option<Vec<String>> {
    let mut words = Vec::new();
    let mut word: Option<String> = None;
    let mut characters = text.chars();
    while let Some(character) = characters.next() {
        match character {
            ' ' | '\t' | '\r' | '\n' => words.extend(word.take()),
            '\\' => word.get_or_insert_default().push(characters.next()?),
            '\'' | '"' => {
                let current = word.get_or_insert_default();
                loop {
                    match characters.next()? {
                        closing if closing == character => break,
                        '\\' if character == '"' => {
                            let escaped = characters.next()?;
                            if !matches!(escaped, '"' | '\\') {
                                current.push('\\');
                            }
                            current.push(escaped);
                        }
                        quoted => current.push(quoted),
                    }
                }
            }
            plain => word.get_or_insert_default().push(plain),
        }
    }
    words.extend(word);
    Some(words)
}
