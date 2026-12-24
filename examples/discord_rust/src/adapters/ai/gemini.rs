//! The Gemini API behind the Ai port.
use async_trait::async_trait;

use crate::machine::job::Loaded;
use crate::ports::read::Ai;

pub struct Gemini {
    http: reqwest::Client,
}

impl Gemini {
    pub fn new() -> Gemini {
        Gemini { http: reqwest::Client::new() }
    }
}

#[async_trait]
impl Ai for Gemini {
    async fn ask(&self, prompt: &str) -> Loaded {
        let key = std::env::var("GEMINI_API_KEY").map_err(|error| error.to_string())?;
        let reply = self.http.post("https://generativelanguage.googleapis.com/v1beta/models").header("x-api-key", key).body(prompt.to_owned()).send().await;
        reply.map_err(|error| error.to_string())?.text().await.map_err(|error| error.to_string())
    }
}
