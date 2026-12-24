//! The one way to write to the log and to save the final record.
use crate::ports::write::Store;

pub fn save_log(store: &dyn Store, job_id: &str, line: &str) -> Result<(), String> {
    store.log(job_id, line)
}

pub fn save_record(store: &dyn Store, job_id: &str, record: &str, expired: &[String]) -> Result<(), String> {
    store.save(job_id, record, expired)
}
