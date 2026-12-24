//! Is this channel allowed?
use crate::machine::job::Event;

pub fn check_channel(event: &Event) -> bool {
    event.allowed.contains(&event.channel)
}
