//! What only a post step may do to the outside.
use std::sync::Arc;

use async_trait::async_trait;

#[async_trait]
pub trait WriteChat: Send + Sync {
    async fn send(&self, target: &str, text: &str) -> Result<(), String>;
}

pub trait Store: Send + Sync {
    fn log(&self, job_id: &str, line: &str) -> Result<(), String>;
    fn save(&self, job_id: &str, record: &str, expired: &[String]) -> Result<(), String>;
}

pub struct WritePort {
    pub chat: Arc<dyn WriteChat>,
    pub store: Arc<dyn Store>,
}
