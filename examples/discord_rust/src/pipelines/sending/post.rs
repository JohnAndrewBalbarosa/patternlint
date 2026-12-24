//! Sends one part at a time and logs each one, then counts the tries.
use crate::machine::{job::{Job, Loaded}, state::Outcome};
use crate::ports::write::WritePort;
use crate::mediators::send_log_mediator::send_log_mediator;

const MAX_TRIES: u8 = 3;

pub async fn post(job: Job, target: Loaded, parts: Vec<String>, write: &WritePort) -> (Job, Outcome) {
    let sent = match target {
        Ok(channel) => send_log_mediator(write, &job.id, &channel, &parts).await,
        Err(error) => Err(error),
    };
    let tries = job.tries + 1;
    match sent {
        Ok(()) => (job, Outcome::Sent),
        Err(_) if tries < MAX_TRIES => (Job { tries, ..job }, Outcome::Retry),
        Err(reason) => (Job { tries, reason, ..job }, Outcome::GaveUp),
    }
}
