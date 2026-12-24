//! Is the owner away right now?
use crate::machine::job::Event;
use crate::ports::read::ReadPort;

pub fn load_status(read: &ReadPort, event: &Event) -> bool {
    !event.text.is_empty() && read.files.setting("away") != "no"
}
