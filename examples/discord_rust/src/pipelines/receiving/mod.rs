//! Receiving: is this event for us, and where should it go?
#[path = "check_author.threadsafe.rs"]
mod check_author;
mod check_channel;
mod load_status;
mod pick_route;
mod post;
mod pre;

use crate::machine::{job::Job, state::Outcome};
use crate::ports::Ports;

pub async fn receiving(job: Job, ports: &Ports) -> (Job, Outcome) {
    let event = pre::pre(&job);
    let channel_ok = check_channel::check_channel(&event);
    let author_ok = check_author::check_author(&event);
    let away = load_status::load_status(&ports.read, &event);
    let route = pick_route::pick_route(channel_ok, author_ok, away);
    post::post(job, route, &ports.write)
}
