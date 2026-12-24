//! Discord over its REST API: the only file that knows Discord exists.
use async_trait::async_trait;

use crate::machine::job::Loaded;
use crate::ports::read::ReadChat;
use crate::ports::write::WriteChat;

const API: &str = "https://discord.com/api/v10";

pub struct Discord {
    http: reqwest::Client,
}

impl Discord {
    pub fn new() -> Discord {
        Discord { http: reqwest::Client::new() }
    }

    async fn get(&self, path: &str) -> Loaded {
        let reply = self.http.get(format!("{API}/{path}")).send().await.map_err(|error| error.to_string())?;
        reply.text().await.map_err(|error| error.to_string())
    }
}

#[async_trait]
impl ReadChat for Discord {
    async fn messages(&self, channel: &str) -> Loaded {
        self.get(&format!("channels/{channel}/messages")).await
    }

    async fn stats(&self, channel: &str) -> Loaded {
        self.get(&format!("channels/{channel}")).await
    }

    async fn can_send(&self, channel: &str) -> bool {
        self.get(&format!("channels/{channel}")).await.is_ok()
    }
}

#[async_trait]
impl WriteChat for Discord {
    async fn send(&self, target: &str, text: &str) -> Result<(), String> {
        let body = serde_json::json!({ "content": text }).to_string();
        let sent = self.http.post(format!("{API}/channels/{target}/messages")).body(body).send().await;
        sent.map(|_| ()).map_err(|error| error.to_string())
    }
}
