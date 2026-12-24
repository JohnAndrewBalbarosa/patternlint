//! What was done and why.
use crate::machine::job::Facts;

pub fn build_decision(facts: &Facts) -> String {
    let action = if facts.reason.is_empty() { "replied" } else { "escalated" };
    format!("{action}: {}", facts.reason)
}
