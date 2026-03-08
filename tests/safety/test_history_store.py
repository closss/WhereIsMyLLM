from aet.safety.history import HistoryStore


def test_history_store_writes_json_record(tmp_path):
    store = HistoryStore(root=tmp_path)
    record = {"operation": "switch_endpoint", "status": "ok"}
    path = store.append(record)
    assert path.exists()
    assert "switch_endpoint" in path.read_text(encoding="utf-8")
