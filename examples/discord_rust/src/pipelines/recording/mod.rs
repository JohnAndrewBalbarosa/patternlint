//! Recording: save what happened and why.
mod build_decision;
mod build_stats;
mod find_expired;
mod post;
mod pre;

use crate::machine::{job::Job, state::Outcome};
use crate::ports::Ports;

pub async fn recording(job: Job, ports: &Ports) -> (Job, Outcome) {
    let facts = pre::pre(&job);
    let decision = build_decision::build_decision(&facts);
    let stats = build_stats::build_stats(&facts);
    let expired = find_expired::find_expired(&ports.read, &facts);
    post::post(job, decision, stats, expired, &ports.write)
}
