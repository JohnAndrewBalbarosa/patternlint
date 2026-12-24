//! Settings and persona from the config folder.
use std::path::PathBuf;

use crate::machine::job::Loaded;
use crate::ports::read::ReadFiles;

pub struct Files {
    folder: PathBuf,
}

impl Files {
    pub fn open(folder: &str) -> Files {
        Files { folder: PathBuf::from(folder) }
    }
}

impl ReadFiles for Files {
    fn persona(&self) -> Loaded {
        std::fs::read_to_string(self.folder.join("persona.md")).map_err(|error| error.to_string())
    }

    fn setting(&self, name: &str) -> String {
        let text = std::fs::read_to_string(self.folder.join("settings.toml")).unwrap_or_default();
        let table: toml::Table = text.parse().unwrap_or_default();
        table.get(name).and_then(|value| value.as_str()).unwrap_or_default().to_owned()
    }
}
