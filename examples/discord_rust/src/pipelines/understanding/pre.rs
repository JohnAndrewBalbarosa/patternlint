//! Cleans the text and cuts off mentions.
use crate::machine::job::{Job, Question};

pub fn pre(job: &Job) -> Question {
    let words: Vec<&str> = job.text.split_whitespace().filter(|word| !word.starts_with('@')).collect();
    Question { channel: job.channel.clone(), text: words.join(" ") }
}
