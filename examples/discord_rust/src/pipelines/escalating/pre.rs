//! Takes the message, the reason and the draft if there is one.
use crate::machine::job::{Case, Job};

pub fn pre(job: &Job) -> Case {
    Case {
        job_id: job.id.clone(),
        channel: job.channel.clone(),
        author: job.author.clone(),
        text: job.text.clone(),
        reason: job.reason.clone(),
    }
}
