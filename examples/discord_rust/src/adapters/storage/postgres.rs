//! The same port on Postgres. Swapped in with one setting.
use crate::ports::write::Store;

pub struct Postgres {
    pool: sqlx::PgPool,
}

impl Postgres {
    pub fn new() -> Postgres {
        let url = std::env::var("DATABASE_URL").expect("DATABASE_URL is set");
        Postgres { pool: sqlx::PgPool::connect_lazy(&url).expect("DATABASE_URL is valid") }
    }
}

impl Store for Postgres {
    fn log(&self, job_id: &str, line: &str) -> Result<(), String> {
        todo!("insert {job_id} and {line} with {:?}", self.pool)
    }

    fn save(&self, job_id: &str, record: &str, expired: &[String]) -> Result<(), String> {
        todo!("one transaction: save {job_id} {record}, delete {expired:?}")
    }
}
