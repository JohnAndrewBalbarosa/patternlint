//! Splits what is over the limit of Discord.
const LIMIT: usize = 2000;

pub fn split_text(text: &str) -> Vec<String> {
    let letters: Vec<char> = text.chars().collect();
    letters.chunks(LIMIT).map(|part| part.iter().collect()).collect()
}
