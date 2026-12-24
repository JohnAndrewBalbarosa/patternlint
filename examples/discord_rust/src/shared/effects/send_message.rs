//! The one way to send. Every post that sends uses this.
use crate::ports::write::WriteChat;

pub async fn send_message(chat: &dyn WriteChat, target: &str, text: &str) -> Result<(), String> {
    chat.send(target, text).await
}
