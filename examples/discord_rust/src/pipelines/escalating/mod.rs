//! Escalating: hand it to the owner, with a summary and a link.
mod build_link;
mod build_notice;
mod build_summary;
mod post;
mod pre;

use crate::machine::{job::Job, state::Outcome};
use crate::ports::Ports;

pub async fn escalating(job: Job, ports: &Ports) -> (Job, Outcome) {
    let case = pre::pre(&job);
    let summary = build_summary::build_summary(&case);
    let link = build_link::build_link(&case);
    let notice = build_notice::build_notice(&case);
    post::post(job, summary, link, notice, &ports.write).await
}
