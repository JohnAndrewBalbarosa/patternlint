//! The log and the records in one SQLite file.
use std::sync::Mutex;

use rusqlite::Connection;

use crate::ports::write::Store;

pub struct Sqlite {
    db: Mutex<Connection>,
}

impl Sqlite {
    pub fn open(path: &str) -> Sqlite {
        Sqlite { db: Mutex::new(Connection::open(path).expect("the database file can be opened")) }
    }
}

impl Store for Sqlite {
    fn log(&self, job_id: &str, line: &str) -> Result<(), String> {
        let db = self.db.lock().map_err(|error| error.to_string())?;
        db.execute("INSERT INTO log (job, line) VALUES (?1, ?2)", [job_id, line]).map(|_| ()).map_err(|error| error.to_string())
    }

    fn save(&self, job_id: &str, record: &str, expired: &[String]) -> Result<(), String> {
        let mut db = self.db.lock().map_err(|error| error.to_string())?;
        let all = db.transaction().map_err(|error| error.to_string())?;
        all.execute("INSERT INTO records (job, record) VALUES (?1, ?2)", [job_id, record]).map_err(|error| error.to_string())?;
        for old in expired {
            all.execute("DELETE FROM records WHERE job = ?1", [old]).map_err(|error| error.to_string())?;
        }
        all.commit().map_err(|error| error.to_string())
    }
}
