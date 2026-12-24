//! The messages of the day.
use crate::machine::job::{Loaded, Range};
use crate::ports::read::ReadPort;

pub async fn load_messages(read: &ReadPort, range: &Range) -> Loaded {
    let mut all = String::new();
    for channel in &range.channels {
        all += &read.chat.messages(channel).await?;
    }
    Ok(all)
}
