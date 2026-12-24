//! Discord away-assistant: the DFA and the setup, nothing else.
//! NEVER COMPILED: there was no rustc where this was written. It shows the shape of the design, not a working bot.
//! Crates it would need: tokio, async-trait, serde_json, toml, reqwest, rusqlite, sqlx.

mod machine {
    pub mod gate;
    pub mod job;
    pub mod state;
}
mod ports {
    pub mod read;
    pub mod write;

    pub struct Ports {
        pub read: read::ReadPort,
        pub write: write::WritePort,
    }
}
mod adapters {
    pub mod ai {
        pub mod claude;
        pub mod gemini;
    }
    pub mod config {
        pub mod files;
    }
    pub mod messenger {
        pub mod discord;
    }
    pub mod storage {
        pub mod postgres;
        pub mod sqlite;
    }
}
mod mediators {
    #[path = "send_log_mediator.threaded.rs"]
    pub mod send_log_mediator;
}
mod pipelines {
    pub mod drafting;
    pub mod escalating;
    pub mod receiving;
    pub mod recording;
    pub mod reviewing;
    pub mod sending;
    pub mod summarizing;
    pub mod understanding;
}
mod shared {
    pub mod effects {
        pub mod save_record;
        pub mod send_message;
    }
    pub mod nodes {
        pub mod ask_ai;
    }
}

use std::sync::Arc;

use adapters::{ai::claude::Claude, ai::gemini::Gemini, config::files::Files, messenger::discord::Discord};
use adapters::{storage::postgres::Postgres, storage::sqlite::Sqlite};
use machine::{gate, job::Job, state::State};
use pipelines::{drafting, escalating, receiving, recording, reviewing, sending, summarizing, understanding};
use ports::{read::Ai, read::ReadPort, write::Store, write::WritePort, Ports};

/// Runs one job until it is done, or parked until the owner answers.
async fn run(mut job: Job, mut state: State, ports: &Ports) -> (Job, State) {
    while !matches!(state, State::Done | State::Waiting) {
        let (next_job, outcome) = match state {
            State::Receiving => receiving::receiving(job, ports).await,
            State::Understanding => understanding::understanding(job, ports).await,
            State::Drafting => drafting::drafting(job, ports).await,
            State::Reviewing => reviewing::reviewing(job, ports).await,
            State::Summarizing => summarizing::summarizing(job, ports).await,
            State::Sending => sending::sending(job, ports).await,
            State::Escalating => escalating::escalating(job, ports).await,
            State::Recording => recording::recording(job, ports).await,
            State::Waiting | State::Done => unreachable!("the loop stops before these"),
        };
        job = next_job;
        state = gate::next_state(state, outcome);
    }
    (job, state)
}

fn setup() -> Ports {
    let files = Arc::new(Files::open("config"));
    let ai: Arc<dyn Ai> = match files.setting("provider").as_str() {
        "gemini" => Arc::new(Gemini::new()),
        _ => Arc::new(Claude::new()),
    };
    let store: Arc<dyn Store> = match files.setting("storage").as_str() {
        "postgres" => Arc::new(Postgres::new()),
        _ => Arc::new(Sqlite::open("assistant.db")),
    };
    let discord = Arc::new(Discord::new());
    Ports {
        read: ReadPort { ai, chat: discord.clone(), files },
        write: WritePort { chat: discord, store },
    }
}

#[tokio::main]
async fn main() {
    let ports = setup();
    let job = Job::from_event("general", "ana", "@bot when is the next event?");
    let (_job, _state) = run(job, State::Receiving, &ports).await;
}
