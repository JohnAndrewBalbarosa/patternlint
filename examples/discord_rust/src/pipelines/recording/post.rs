//! One transaction: save everything and delete what expired.
use crate::machine::{job::Job, state::Outcome};
use crate::ports::write::WritePort;
use crate::shared::effects::save_record::save_record;

pub fn post(job: Job, decision: String, stats: String, expired: Vec<String>, write: &WritePort) -> (Job, Outcome) {
    let record = format!("{decision}\n{stats}");
    let saved = save_record(&*write.store, &job.id, &record, &expired);
    (job, if saved.is_ok() { Outcome::Saved } else { Outcome::Failed })
}
