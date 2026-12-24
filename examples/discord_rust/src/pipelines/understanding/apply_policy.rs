//! REPLY or ESCALATE. The hard rules always win.
use crate::machine::job::{Decision, Loaded};

pub fn apply_policy(answer: Loaded, sensitive: bool) -> Decision {
    match answer {
        Ok(text) if !sensitive && !text.contains("ESCALATE") => Decision::Reply(text),
        Ok(_) => Decision::Escalate("needs the owner".to_owned()),
        Err(error) => Decision::Escalate(error),
    }
}
