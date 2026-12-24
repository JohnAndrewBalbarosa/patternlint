//! Splits decision, stats and expiry.
use crate::machine::job::{Facts, Job};

pub fn pre(job: &Job) -> Facts {
    Facts { reason: job.reason.clone(), letters: job.draft.len(), tries: job.tries, old_jobs: Vec::new() }
}
