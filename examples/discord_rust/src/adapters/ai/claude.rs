//! The Claude API behind the Ai port.
use async_trait::async_trait;

use crate::machine::job::Loaded;
use crate::ports::read::Ai;

pub struct Claude {
    http: reqwest::Client,
}

impl Claude {
    pub fn new() -> Claude {
        Claude { http: reqwest::Client::new() }
    }
}

#[async_trait]
impl Ai for Claude {
    async fn ask(&self, prompt: &str) -> Loaded {
        let key = std::env::var("ANTHROPIC_API_KEY").map_err(|error| error.to_string())?;
        let reply = self.http.post("https://api.anthropic.com/v1/messages").header("x-api-key", key).body(prompt.to_owned()).send().await;
        reply.map_err(|error| error.to_string())?.text().await.map_err(|error| error.to_string())
    }
}
