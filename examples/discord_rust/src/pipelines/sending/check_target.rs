//! Does the channel still exist, and may we write there?
use crate::machine::job::{Loaded, Message};
use crate::ports::read::ReadPort;

pub async fn check_target(read: &ReadPort, message: &Message) -> Loaded {
    let allowed = read.chat.can_send(&message.channel).await;
    allowed.then(|| message.channel.clone()).ok_or_else(|| "cannot send there".to_owned())
}
