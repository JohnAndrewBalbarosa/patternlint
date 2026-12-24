//! Logs the route and gives back the outcome.
use crate::machine::{job::{Job, Route}, state::Outcome};
use crate::ports::write::WritePort;
use crate::shared::effects::save_record::save_log;

pub fn post(job: Job, route: Route, write: &WritePort) -> (Job, Outcome) {
    let outcome = match route {
        Route::Answer => Outcome::Mention,
        Route::Ignore => Outcome::Ignore,
    };
    let logged = save_log(&*write.store, &job.id, &format!("route: {outcome:?}"));
    (job, if logged.is_ok() { outcome } else { Outcome::Failed })
}
