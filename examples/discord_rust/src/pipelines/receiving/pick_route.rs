//! Puts the three answers together and picks a route.
use crate::machine::job::Route;

/// Announce and Tick start as jobs of their own (a command of the owner, the clock), so they are not picked here.
pub fn pick_route(channel_ok: bool, author_ok: bool, away: bool) -> Route {
    if channel_ok && author_ok && away { Route::Answer } else { Route::Ignore }
}
