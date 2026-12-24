//! The data passed from state to state. Data only, no logic.

/// Text that was loaded or written, or why that failed. Nodes pass a failure on, post turns it into an outcome.
pub type Loaded = Result<String, String>;

#[derive(Clone, Debug, Default)]
pub struct Job {
    pub id: String,
    pub channel: String,
    pub author: String,
    pub text: String,
    pub allowed_channels: Vec<String>,
    pub owner: String,
    pub draft: String,
    pub notes: String,
    pub reason: String,
    pub tries: u8,
}

impl Job {
    pub fn from_event(channel: &str, author: &str, text: &str) -> Job {
        Job { channel: channel.into(), author: author.into(), text: text.into(), ..Job::default() }
    }
}

// What one step hands to the next. It lives here because the steps of a pipeline may not import each other.

pub struct Event {
    pub channel: String,
    pub allowed: Vec<String>,
    pub author: String,
    pub text: String,
}

pub enum Route {
    Answer,
    Ignore,
}

pub struct Question {
    pub channel: String,
    pub text: String,
}

pub enum Decision {
    Reply(String),
    Escalate(String),
}

pub struct Request {
    pub channel: String,
    pub topic: String,
    pub notes: String,
}

pub struct Draft {
    pub job_id: String,
    pub channel: String,
    pub text: String,
}

pub struct Range {
    pub channels: Vec<String>,
}

pub struct Message {
    pub channel: String,
    pub text: String,
}

pub struct Case {
    pub job_id: String,
    pub channel: String,
    pub author: String,
    pub text: String,
    pub reason: String,
}

pub struct Facts {
    pub reason: String,
    pub letters: usize,
    pub tries: u8,
    pub old_jobs: Vec<String>,
}
