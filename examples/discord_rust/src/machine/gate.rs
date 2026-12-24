//! The phase gate: every transition of the machine, in one place.
//! Every state is named, so the compiler says it when a new one is forgotten here.
use crate::machine::state::{Outcome, State};

pub fn next_state(state: State, outcome: Outcome) -> State {
    match state {
        State::Receiving => match outcome {
            Outcome::Mention => State::Understanding,
            Outcome::Announce => State::Drafting,
            Outcome::Tick => State::Summarizing,
            Outcome::Ignore => State::Done,
            Outcome::Failed => State::Escalating,
            other => impossible(state, other),
        },
        State::Understanding => match outcome {
            Outcome::Answer => State::Sending,
            Outcome::NeedOwner => State::Escalating,
            Outcome::Failed => State::Escalating,
            other => impossible(state, other),
        },
        State::Drafting => match outcome {
            Outcome::Ready => State::Reviewing,
            Outcome::Failed => State::Escalating,
            other => impossible(state, other),
        },
        State::Reviewing => match outcome {
            Outcome::Asked => State::Waiting,
            Outcome::Failed => State::Escalating,
            other => impossible(state, other),
        },
        State::Waiting => match outcome {
            Outcome::Approved => State::Sending,
            Outcome::Edit => State::Drafting,
            Outcome::Rejected => State::Recording,
            Outcome::Expired => State::Recording,
            other => impossible(state, other),
        },
        State::Summarizing => match outcome {
            Outcome::Ready => State::Sending,
            Outcome::Failed => State::Escalating,
            other => impossible(state, other),
        },
        State::Sending => match outcome {
            Outcome::Sent => State::Recording,
            Outcome::Retry => State::Sending,
            Outcome::GaveUp => State::Escalating,
            other => impossible(state, other),
        },
        State::Escalating => match outcome {
            Outcome::Notified => State::Recording,
            Outcome::Failed => State::Recording,
            other => impossible(state, other),
        },
        State::Recording => match outcome {
            Outcome::Saved => State::Done,
            Outcome::Failed => State::Done,
            other => impossible(state, other),
        },
        State::Done => State::Done,
    }
}

fn impossible(state: State, outcome: Outcome) -> State {
    panic!("no way out of {state:?} with {outcome:?}")
}
