//! Every state and outcome. Names only, no logic.

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum State {
    Receiving,
    Understanding,
    Drafting,
    Reviewing,
    Waiting,
    Summarizing,
    Sending,
    Escalating,
    Recording,
    Done,
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub enum Outcome {
    Mention,
    Announce,
    Tick,
    Ignore,
    Failed,
    Answer,
    NeedOwner,
    Ready,
    Asked,
    Approved,
    Edit,
    Rejected,
    Expired,
    Sent,
    Retry,
    GaveUp,
    Notified,
    Saved,
}
