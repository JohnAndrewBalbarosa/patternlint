//! Takes the event apart: who, where, what was said.
use crate::machine::job::{Event, Job};

pub fn pre(job: &Job) -> Event {
    Event {
        channel: job.channel.clone(),
        allowed: job.allowed_channels.clone(),
        author: job.author.clone(),
        text: job.text.trim().to_owned(),
    }
}
