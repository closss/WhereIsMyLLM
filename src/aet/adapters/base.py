from pathlib import Path
from typing import Protocol


class ToolAdapter(Protocol):
    config_path: Path

    def switch_endpoint(self, base_url: str, model: str):
        ...
