from pathlib import Path

from aet.adapters.codex import CodexAdapter


def test_switch_creates_backup_and_writes_base_url(tmp_path: Path):
    cfg = tmp_path / "config.toml"
    cfg.write_text('base_url = "https://old.example/v1"\n', encoding="utf-8")
    adapter = CodexAdapter(config_path=cfg)
    out = adapter.switch_endpoint(base_url="https://new.example/v1", model="gpt-4.1")
    assert out.backup_path.exists()
    assert "new.example" in cfg.read_text(encoding="utf-8")
