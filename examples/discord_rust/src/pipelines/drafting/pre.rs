//! Splits topic, channel and edit notes.
use crate::machine::job::{Job, Request};

pub fn pre(job: &Job) -> Request {
    Request { channel: job.channel.clone(), topic: job.text.clone(), notes: job.notes.clone() }
}
