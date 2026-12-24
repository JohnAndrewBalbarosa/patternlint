//! Reviewing: show the draft to the owner. After this the job only waits.
mod build_buttons;
mod build_preview;
mod post;
mod pre;

use crate::machine::{job::Job, state::Outcome};
use crate::ports::Ports;

pub async fn reviewing(job: Job, ports: &Ports) -> (Job, Outcome) {
    let draft = pre::pre(&job);
    let preview = build_preview::build_preview(&draft);
    let buttons = build_buttons::build_buttons(&draft);
    post::post(job, preview, buttons, &ports.write).await
}
