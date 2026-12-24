//! Splits target and text.
use crate::machine::job::{Job, Message};

pub fn pre(job: &Job) -> Message {
    Message { channel: job.channel.clone(), text: job.draft.clone() }
}
