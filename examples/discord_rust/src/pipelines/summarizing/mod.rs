//! Summarizing: the daily summary of the server.
mod group_topics;
mod load_messages;
mod load_stats;
mod post;
mod pre;

use crate::machine::{job::Job, state::Outcome};
use crate::ports::Ports;
use crate::shared::nodes::ask_ai::ask_ai;

pub async fn summarizing(job: Job, ports: &Ports) -> (Job, Outcome) {
    let range = pre::pre(&job);
    let (messages, stats) = tokio::join!(
        load_messages::load_messages(&ports.read, &range),
        load_stats::load_stats(&ports.read, &range),
    );
    let topics = group_topics::group_topics(messages);
    let summary = ask_ai(&ports.read, "Summarize the day.", [&topics, &stats]).await;
    post::post(job, summary, &ports.write)
}
