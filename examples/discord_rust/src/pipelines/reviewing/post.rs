//! Sends the preview, then the job is parked until the owner answers.
use crate::machine::{job::Job, state::Outcome};
use crate::ports::write::WritePort;
use crate::shared::effects::save_record::save_log;
use crate::shared::effects::send_message::send_message;

pub async fn post(job: Job, preview: String, buttons: String, write: &WritePort) -> (Job, Outcome) {
    let message = format!("{preview}\n{buttons}");
    let logged = save_log(&*write.store, &job.id, "preview: pending");
    let sent = send_message(&*write.chat, &job.owner, &message).await;
    let closed = save_log(&*write.store, &job.id, &format!("preview: {sent:?}"));
    let outcome = if logged.and(sent).and(closed).is_ok() { Outcome::Asked } else { Outcome::Failed };
    (job, outcome)
}
