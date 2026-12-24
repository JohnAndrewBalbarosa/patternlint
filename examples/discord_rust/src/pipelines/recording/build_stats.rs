//! Counts for the daily summary.
use crate::machine::job::Facts;

pub fn build_stats(facts: &Facts) -> String {
    format!("letters: {}, tries: {}", facts.letters, facts.tries)
}
