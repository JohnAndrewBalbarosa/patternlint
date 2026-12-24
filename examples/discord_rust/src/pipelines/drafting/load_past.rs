//! Loads old announcements, so the new one fits, with the topic last.
use crate::machine::job::{Loaded, Request};
use crate::ports::read::ReadPort;

pub async fn load_past(read: &ReadPort, request: &Request) -> Loaded {
    let past = read.chat.messages(&request.channel).await?;
    Ok(format!("{past}\nTopic: {}", request.topic))
}
