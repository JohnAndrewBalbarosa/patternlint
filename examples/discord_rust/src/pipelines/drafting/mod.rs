//! Drafting: write an announcement. The job comes back here when the owner wants a change.
mod check_draft;
mod load_past;
mod load_persona;
mod post;
mod pre;

use crate::machine::{job::Job, state::Outcome};
use crate::ports::Ports;
use crate::shared::nodes::ask_ai::ask_ai;

pub async fn drafting(job: Job, ports: &Ports) -> (Job, Outcome) {
    let request = pre::pre(&job);
    let (persona, past) = tokio::join!(
        load_persona::load_persona(&ports.read, &request),
        load_past::load_past(&ports.read, &request),
    );
    let draft = ask_ai(&ports.read, "Write the announcement.", [&persona, &past]).await;
    let checked = check_draft::check_draft(draft);
    post::post(job, checked, &ports.write)
}
