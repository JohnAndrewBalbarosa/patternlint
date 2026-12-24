//! Packs the summary as a message for the owner.
use crate::machine::{job::{Job, Loaded}, state::Outcome};
use crate::ports::write::WritePort;
use crate::shared::effects::save_record::save_log;

pub fn post(job: Job, summary: Loaded, write: &WritePort) -> (Job, Outcome) {
    let (job, outcome) = match summary {
        Ok(draft) => (Job { draft, ..job }, Outcome::Ready),
        Err(reason) => (Job { reason, ..job }, Outcome::Failed),
    };
    let logged = save_log(&*write.store, &job.id, &format!("summary: {outcome:?}"));
    (job, if logged.is_ok() { outcome } else { Outcome::Failed })
}
