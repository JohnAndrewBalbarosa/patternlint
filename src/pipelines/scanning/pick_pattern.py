"""Which pattern is this project meant to follow? The settings decide; without them the folder names do."""


def pick_pattern(config: dict, files: dict[str, str]) -> str:
    if config.get("pattern"):
        return config["pattern"]
    folders = {path.split("/")[0] for path in files if "/" in path}
    names = config["controller-gateway"]
    if {names["sub_controllers"], names["sub_gateways"], names["main_controller"], names["main_gateway"]} & folders:
        return "controller-gateway"
    return "dfa-dag" if {"machine", "pipelines"} & folders else ""
