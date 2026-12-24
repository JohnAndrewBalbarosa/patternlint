//! Takes the channels to read.
use crate::machine::job::{Job, Range};

pub fn pre(job: &Job) -> Range {
    Range { channels: job.allowed_channels.clone() }
}
