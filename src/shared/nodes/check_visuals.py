"""Every project has pictures, and they are not older than the code. Only names and dates are compared."""
from machine.job import Finding, Visuals


def check_visuals(visuals: Visuals, settings: dict) -> list[Finding]:
    dates = [(name.rsplit(".", 1)[-1], date) for name, date in visuals.files]
    missing = [what for what, kinds in (("UML file", settings["uml"]), ("image", settings["images"]))
               if not any(f".{kind}" in kinds for kind, _ in dates)]
    if missing:
        return [Finding("common/visuals-missing", visuals.folder, 1, f"no {' and no '.join(missing)} in {visuals.folder}/")]
    behind = visuals.code_date - max(date for _, date in dates)
    if visuals.newest_code and behind > settings["margin_minutes"] * 60:
        return [Finding("common/visuals-old", visuals.folder, 1,
                        f"{behind / 60:.0f} minutes older than {visuals.newest_code}")]
    return []
