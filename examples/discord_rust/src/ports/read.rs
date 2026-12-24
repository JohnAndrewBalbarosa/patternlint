//! What pipelines may ask from outside. Reading only.
use std::sync::Arc;

use async_trait::async_trait;

use crate::machine::job::Loaded;

#[async_trait]
pub trait Ai: Send + Sync {
    async fn ask(&self, prompt: &str) -> Loaded;
}

#[async_trait]
pub trait ReadChat: Send + Sync {
    async fn messages(&self, channel: &str) -> Loaded;
    async fn stats(&self, channel: &str) -> Loaded;
    async fn can_send(&self, channel: &str) -> bool;
}

pub trait ReadFiles: Send + Sync {
    fn persona(&self) -> Loaded;
    fn setting(&self, name: &str) -> String;
}

pub struct ReadPort {
    pub ai: Arc<dyn Ai>,
    pub chat: Arc<dyn ReadChat>,
    pub files: Arc<dyn ReadFiles>,
}
