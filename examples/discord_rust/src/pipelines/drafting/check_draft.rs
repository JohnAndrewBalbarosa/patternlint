//! Does it fit, and is there no forbidden ping?
use crate::machine::job::Loaded;

const LIMIT: usize = 4000;

pub fn check_draft(draft: Loaded) -> Loaded {
    let text = draft?;
    if text.len() > LIMIT || text.contains("@everyone") {
        return Err("the draft is too long or pings everyone".to_owned());
    }
    Ok(text)
}
