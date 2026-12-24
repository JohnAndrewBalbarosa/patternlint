//! Puts the draft in the Job.
use crate::machine::{job::{Job, Loaded}, state::Outcome};
use crate::ports::write::WritePort;
use crate::shared::effects::save_record::save_log;

pub fn post(job: Job, checked: Loaded, write: &WritePort) -> (Job, Outcome) {
    let (job, outcome) = match checked {
        Ok(draft) => (Job { draft, ..job }, Outcome::Ready),
        Err(reason) => (Job { reason, ..job }, Outcome::Failed),
    };
    let logged = save_log(&*write.store, &job.id, &format!("checked: {outcome:?}"));
    (job, if logged.is_ok() { outcome } else { Outcome::Failed })
}
