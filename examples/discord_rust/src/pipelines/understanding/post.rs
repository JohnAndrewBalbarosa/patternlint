//! Packs the reply, or the reason why the owner is needed.
use crate::machine::{job::{Decision, Job}, state::Outcome};
use crate::ports::write::WritePort;
use crate::shared::effects::save_record::save_log;

pub fn post(job: Job, decision: Decision, write: &WritePort) -> (Job, Outcome) {
    let (job, outcome) = match decision {
        Decision::Reply(draft) => (Job { draft, ..job }, Outcome::Answer),
        Decision::Escalate(reason) => (Job { reason, ..job }, Outcome::NeedOwner),
    };
    let logged = save_log(&*write.store, &job.id, &format!("decision: {outcome:?}"));
    (job, if logged.is_ok() { outcome } else { Outcome::Failed })
}
