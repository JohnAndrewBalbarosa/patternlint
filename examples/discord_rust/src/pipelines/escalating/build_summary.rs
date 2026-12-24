//! A short summary and the reason.
use crate::machine::job::Case;

pub fn build_summary(case: &Case) -> String {
    format!("{} asked: {}\nWhy you: {}", case.author, case.text, case.reason)
}
