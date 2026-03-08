import json
from datetime import datetime
from pathlib import Path


class HistoryStore:
    def __init__(self, root: Path):
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)

    def append(self, record: dict) -> Path:
        fn = datetime.utcnow().strftime("%Y-%m-%d.jsonl")
        path = self.root / fn
        with path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
        return path
