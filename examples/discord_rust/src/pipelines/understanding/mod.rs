//! Understanding: should the AI answer, or the owner?
mod apply_policy;
mod find_sensitive;
mod load_context;
mod load_persona;
mod post;
mod pre;

use crate::machine::{job::Job, state::Outcome};
use crate::ports::Ports;
use crate::shared::nodes::ask_ai::ask_ai;

pub async fn understanding(job: Job, ports: &Ports) -> (Job, Outcome) {
    let question = pre::pre(&job);
    let (context, persona) = tokio::join!(
        load_context::load_context(&ports.read, &question),
        load_persona::load_persona(&ports.read, &question),
    );
    let sensitive = find_sensitive::find_sensitive(&question);
    let answer = ask_ai(&ports.read, "Answer, or say ESCALATE.", [&context, &persona]).await;
    let decision = apply_policy::apply_policy(answer, sensitive);
    post::post(job, decision, &ports.write)
}
