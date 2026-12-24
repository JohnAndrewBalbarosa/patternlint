//! Makes the preview.
use crate::machine::job::Draft;

pub fn build_preview(draft: &Draft) -> String {
    format!("For #{}:\n{}", draft.channel, draft.text)
}
