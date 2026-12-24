//! Tells the owner and the member, with a log line before and after.
use crate::machine::{job::Job, state::Outcome};
use crate::ports::write::WritePort;
use crate::shared::effects::save_record::save_log;
use crate::shared::effects::send_message::send_message;

pub async fn post(job: Job, summary: String, link: String, notice: String, write: &WritePort) -> (Job, Outcome) {
    let logged = save_log(&*write.store, &job.id, "escalation: pending");
    let owner = send_message(&*write.chat, &job.owner, &format!("{summary}\n{link}")).await;
    let member = send_message(&*write.chat, &job.channel, &notice).await;
    let closed = save_log(&*write.store, &job.id, &format!("escalation: {owner:?}, {member:?}"));
    let outcome = if logged.and(owner).and(member).and(closed).is_ok() { Outcome::Notified } else { Outcome::Failed };
    (job, outcome)
}
