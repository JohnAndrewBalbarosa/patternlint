//! direct: send_message <-> save_record: each part is logged while the next one is already being sent
//!
//! Discord is slow and the log is not, so logging runs in its own thread. The channel keeps the order of the parts.
use std::sync::mpsc;
use std::thread;

use crate::ports::write::WritePort;
use crate::shared::effects::save_record::save_log;
use crate::shared::effects::send_message::send_message;

pub async fn send_log_mediator(write: &WritePort, job_id: &str, target: &str, parts: &[String]) -> Result<(), String> {
    let (lines, inbox) = mpsc::channel::<String>();
    let (store, id) = (write.store.clone(), job_id.to_owned());
    let logger = thread::spawn(move || inbox.iter().try_for_each(|line| save_log(&*store, &id, &line)));
    let mut sent = Ok(());
    for (number, part) in parts.iter().enumerate() {
        lines.send(format!("part {number}: pending")).map_err(|error| error.to_string())?;
        sent = send_message(&*write.chat, target, part).await;
        lines.send(format!("part {number}: {sent:?}")).map_err(|error| error.to_string())?;
        if sent.is_err() {
            break;
        }
    }
    drop(lines);
    logger.join().map_err(|_| "the log thread stopped".to_owned())??;
    sent
}
