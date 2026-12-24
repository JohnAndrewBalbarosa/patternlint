//! What the member is told.
use crate::machine::job::Case;

pub fn build_notice(case: &Case) -> String {
    format!("Thanks {}, the owner will answer this one.", case.author)
}
