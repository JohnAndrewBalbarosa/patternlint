//! Loads the tone of the owner.
use crate::machine::job::{Loaded, Question};
use crate::ports::read::ReadPort;

pub async fn load_persona(read: &ReadPort, question: &Question) -> Loaded {
    let persona = read.files.persona()?;
    Ok(format!("{persona}\nChannel: {}", question.channel))
}
