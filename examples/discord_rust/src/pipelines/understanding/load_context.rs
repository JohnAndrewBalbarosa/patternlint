//! Loads the recent talk, with the question last.
use crate::machine::job::{Loaded, Question};
use crate::ports::read::ReadPort;

pub async fn load_context(read: &ReadPort, question: &Question) -> Loaded {
    let talk = read.chat.messages(&question.channel).await?;
    Ok(format!("{talk}\n{}", question.text))
}
