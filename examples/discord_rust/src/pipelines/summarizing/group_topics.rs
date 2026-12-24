//! Puts messages about the same thing together.
use crate::machine::job::Loaded;

pub fn group_topics(messages: Loaded) -> Loaded {
    let text = messages?;
    let mut lines: Vec<&str> = text.lines().collect();
    lines.sort_unstable();
    Ok(lines.join("\n"))
}
