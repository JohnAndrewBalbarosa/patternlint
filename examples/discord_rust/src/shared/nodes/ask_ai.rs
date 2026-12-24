//! The one way to ask the AI, whoever it is. Used by three pipelines.
use crate::machine::job::Loaded;
use crate::ports::read::ReadPort;

/// A part that failed to load stops the question: the failure goes on instead of the answer.
pub async fn ask_ai(read: &ReadPort, task: &str, parts: [&Loaded; 2]) -> Loaded {
    let [first, second] = parts;
    let prompt = format!("{task}\n\n{}\n\n{}", first.clone()?, second.clone()?);
    read.ai.ask(&prompt).await
}
