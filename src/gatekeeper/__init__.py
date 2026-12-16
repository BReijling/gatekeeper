from pathlib import Path

from gatekeeper.containers.container import Container


def init_container(config_path: str | Path = "config.yaml") -> Container:
    container = Container()
    container.config.from_yaml(config_path, required=False)
    return container


__all__ = ["Container", "init_container"]
