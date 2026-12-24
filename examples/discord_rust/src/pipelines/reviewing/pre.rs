//! Takes the draft and its channel.
use crate::machine::job::{Draft, Job};

pub fn pre(job: &Job) -> Draft {
    Draft { job_id: job.id.clone(), channel: job.channel.clone(), text: job.draft.clone() }
}
