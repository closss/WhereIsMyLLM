from dataclasses import dataclass
from datetime import datetime
from pathlib import Path


@dataclass
class SwitchResult:
    backup_path: Path


class CodexAdapter:
    def __init__(self, config_path: Path):
        self.config_path = config_path

    def switch_endpoint(self, base_url: str, model: str) -> SwitchResult:
        stamp = datetime.utcnow().strftime("%Y%m%d%H%M%S")
        backup = self.config_path.with_suffix(f".bak.{stamp}")
        backup.write_text(self.config_path.read_text(encoding="utf-8"), encoding="utf-8")
        self.config_path.write_text(
            f'base_url = "{base_url}"\nmodel = "{model}"\n',
            encoding="utf-8",
        )
        return SwitchResult(backup_path=backup)
