//! Loads the tone of the owner, with the edit notes.
use crate::machine::job::{Loaded, Request};
use crate::ports::read::ReadPort;

pub async fn load_persona(read: &ReadPort, request: &Request) -> Loaded {
    let persona = read.files.persona()?;
    Ok(format!("{persona}\nNotes: {}", request.notes))
}
