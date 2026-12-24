//! Approve, Edit, Reject.
use crate::machine::job::Draft;

pub fn build_buttons(draft: &Draft) -> String {
    ["approve", "edit", "reject"].map(|name| format!("[{name}:{}]", draft.job_id)).join(" ")
}
