//! Which records are past their time?
use crate::machine::job::Facts;
use crate::ports::read::ReadPort;

pub fn find_expired(read: &ReadPort, facts: &Facts) -> Vec<String> {
    let keep: usize = read.files.setting("keep_jobs").parse().unwrap_or(1000);
    facts.old_jobs.iter().skip(keep).cloned().collect()
}
