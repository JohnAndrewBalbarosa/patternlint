//! Hard rules: money, partnership, moderation, personal.
use crate::machine::job::Question;

const TOPICS: [&str; 5] = ["refund", "payment", "partnership", "ban", "address"];

pub fn find_sensitive(question: &Question) -> bool {
    let text = question.text.to_lowercase();
    TOPICS.iter().any(|topic| text.contains(topic))
}
