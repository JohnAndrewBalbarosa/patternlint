//! Takes out @everyone and @here.
use crate::machine::job::Message;

pub fn strip_pings(message: &Message) -> String {
    message.text.replace("@everyone", "everyone").replace("@here", "here")
}
