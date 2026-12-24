//! A link to the message.
use crate::machine::job::Case;

pub fn build_link(case: &Case) -> String {
    format!("https://discord.com/channels/{}/{}", case.channel, case.job_id)
}
