from dataclasses import dataclass


@dataclass
class EnvironmentContext:
    global_base_url: str | None = None
    workspace_base_url: str | None = None
    env_base_url: str | None = None
