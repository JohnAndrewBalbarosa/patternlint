//! Sending: one way to send, for replies, announcements and summaries.
mod check_target;
mod post;
mod pre;
mod split_text;
mod strip_pings;

use crate::machine::{job::Job, state::Outcome};
use crate::ports::Ports;

pub async fn sending(job: Job, ports: &Ports) -> (Job, Outcome) {
    let message = pre::pre(&job);
    let target = check_target::check_target(&ports.read, &message).await;
    let clean = strip_pings::strip_pings(&message);
    let parts = split_text::split_text(&clean);
    post::post(job, target, parts, &ports.write).await
}
