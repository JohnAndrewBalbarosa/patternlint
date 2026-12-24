//! Is it a person and not a bot?
use crate::machine::job::Event;

pub fn check_author(event: &Event) -> bool {
    !event.author.is_empty() && !event.author.ends_with("[bot]")
}
