//! Which pipeline runs in which state. Nothing else knows the pipelines.

use crate::machine::job::Job;
use crate::machine::state::{Outcome, State};
use crate::pipelines::{drafting, escalating, receiving, recording, reviewing, sending, summarizing, understanding};
use crate::Ports;

pub async fn run_state(state: State, job: Job, ports: &Ports) -> (Job, Outcome) {
    match state {
        State::Receiving => receiving::receiving(job, ports).await,
        State::Understanding => understanding::understanding(job, ports).await,
        State::Drafting => drafting::drafting(job, ports).await,
        State::Reviewing => reviewing::reviewing(job, ports).await,
        State::Summarizing => summarizing::summarizing(job, ports).await,
        State::Sending => sending::sending(job, ports).await,
        State::Escalating => escalating::escalating(job, ports).await,
        State::Recording => recording::recording(job, ports).await,
        State::Waiting | State::Done => unreachable!("the loop stops before these"),
    }
}
