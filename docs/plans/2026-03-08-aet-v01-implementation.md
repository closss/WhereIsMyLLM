# AET v0.1 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a production-shaped v0.1 MCP server that supports `Codex + OpenAI-compatible gateway` end-to-end (`scan -> audit -> switch`) with safety and rollback.

**Architecture:** The implementation is split into strict layers: MCP interface, orchestration, routing core, tooling adapter, protocol probes, and safety/history. We keep adapter/profile/probe abstractions first, then implement only Codex + OpenAI-compatible concrete paths. All write operations must pass `dry-run -> confirm token -> backup -> apply -> readback verify`.

**Tech Stack:** Python 3.11+, `mcp` Python SDK, `httpx`, `pydantic`, `pytest`, `pytest-mock`, `tomli-w` (TOML write), stdlib `tomllib`.

---

支持技能引用：`@superpowers/test-driven-development`、`@superpowers/verification-before-completion`、`@superpowers/systematic-debugging`

### Task 1: Project Skeleton + MCP Tool Surface

**Files:**
- Create: `pyproject.toml`
- Create: `src/aet/__init__.py`
- Create: `src/aet/server.py`
- Create: `tests/test_server_smoke.py`

**Step 1: Write the failing test**

```python
# tests/test_server_smoke.py
from aet.server import list_tool_names


def test_mcp_tool_names():
    assert list_tool_names() == [
        "scan_active_routes",
        "run_protocol_audit",
        "switch_endpoint",
    ]
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_server_smoke.py::test_mcp_tool_names -v`  
Expected: FAIL with `ModuleNotFoundError: No module named 'aet'`

**Step 3: Write minimal implementation**

```python
# src/aet/server.py
def list_tool_names() -> list[str]:
    return [
        "scan_active_routes",
        "run_protocol_audit",
        "switch_endpoint",
    ]
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_server_smoke.py::test_mcp_tool_names -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add pyproject.toml src/aet/__init__.py src/aet/server.py tests/test_server_smoke.py
git commit -m "chore: bootstrap aet package and mcp tool surface"
```

### Task 2: Core Models + Error Envelope Contract

**Files:**
- Create: `src/aet/models.py`
- Create: `tests/test_models_error_envelope.py`
- Modify: `src/aet/server.py`

**Step 1: Write the failing test**

```python
# tests/test_models_error_envelope.py
from aet.models import ErrorEnvelope


def test_error_envelope_masks_api_key():
    env = ErrorEnvelope(
        status="error",
        code="INPUT_ERROR",
        message="bad key",
        details={"api_key": "sk-abcdef123456"},
        suggestions=["check key"],
        trace_id="t-1",
    )
    out = env.to_public_dict()
    assert out["details"]["api_key"].startswith("sk-***")
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_models_error_envelope.py::test_error_envelope_masks_api_key -v`  
Expected: FAIL with `ImportError`/`AttributeError` for `ErrorEnvelope`

**Step 3: Write minimal implementation**

```python
# src/aet/models.py
from pydantic import BaseModel


class ErrorEnvelope(BaseModel):
    status: str
    code: str
    message: str
    details: dict
    suggestions: list[str]
    trace_id: str

    def to_public_dict(self) -> dict:
        data = self.model_dump()
        key = data.get("details", {}).get("api_key")
        if isinstance(key, str) and len(key) > 6:
            data["details"]["api_key"] = key[:3] + "***" + key[-2:]
        return data
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_models_error_envelope.py::test_error_envelope_masks_api_key -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/aet/models.py src/aet/server.py tests/test_models_error_envelope.py
git commit -m "feat: add error envelope and public response masking"
```

### Task 3: EnvironmentContext + Route Resolution

**Files:**
- Create: `src/aet/core/context.py`
- Create: `src/aet/core/routing.py`
- Create: `tests/core/test_routing_resolution.py`

**Step 1: Write the failing test**

```python
# tests/core/test_routing_resolution.py
from aet.core.routing import resolve_effective_route


def test_precedence_env_over_workspace_over_global():
    sources = {
        "global": "https://global.example/v1",
        "workspace": "https://workspace.example/v1",
        "env": "https://env.example/v1",
    }
    out = resolve_effective_route(sources)
    assert out == "https://env.example/v1"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/core/test_routing_resolution.py::test_precedence_env_over_workspace_over_global -v`  
Expected: FAIL with missing function

**Step 3: Write minimal implementation**

```python
# src/aet/core/routing.py
def resolve_effective_route(sources: dict[str, str | None]) -> str | None:
    for key in ("env", "workspace", "global"):
        value = sources.get(key)
        if value:
            return value
    return None
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/core/test_routing_resolution.py::test_precedence_env_over_workspace_over_global -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/aet/core/context.py src/aet/core/routing.py tests/core/test_routing_resolution.py
git commit -m "feat: add route precedence resolver and environment context scaffolding"
```

### Task 4: ToolAdapter Abstraction + CodexAdapter Read/Write/Backup

**Files:**
- Create: `src/aet/adapters/base.py`
- Create: `src/aet/adapters/codex.py`
- Create: `tests/adapters/test_codex_adapter_switch.py`
- Modify: `pyproject.toml`

**Step 1: Write the failing test**

```python
# tests/adapters/test_codex_adapter_switch.py
from pathlib import Path
from aet.adapters.codex import CodexAdapter


def test_switch_creates_backup_and_writes_base_url(tmp_path: Path):
    cfg = tmp_path / "config.toml"
    cfg.write_text('base_url = "https://old.example/v1"\n', encoding="utf-8")
    adapter = CodexAdapter(config_path=cfg)
    out = adapter.switch_endpoint(base_url="https://new.example/v1", model="gpt-4.1")
    assert out.backup_path.exists()
    assert "new.example" in cfg.read_text(encoding="utf-8")
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/adapters/test_codex_adapter_switch.py::test_switch_creates_backup_and_writes_base_url -v`  
Expected: FAIL with missing adapter class/method

**Step 3: Write minimal implementation**

```python
# src/aet/adapters/codex.py
from dataclasses import dataclass
from pathlib import Path
from datetime import datetime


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
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/adapters/test_codex_adapter_switch.py::test_switch_creates_backup_and_writes_base_url -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add pyproject.toml src/aet/adapters/base.py src/aet/adapters/codex.py tests/adapters/test_codex_adapter_switch.py
git commit -m "feat: add ToolAdapter contract and Codex adapter switch with backup"
```

### Task 5: Safety History Store (`~/.aet/history/`)

**Files:**
- Create: `src/aet/safety/history.py`
- Create: `tests/safety/test_history_store.py`
- Modify: `src/aet/adapters/codex.py`

**Step 1: Write the failing test**

```python
# tests/safety/test_history_store.py
from aet.safety.history import HistoryStore


def test_history_store_writes_json_record(tmp_path):
    store = HistoryStore(root=tmp_path)
    record = {"operation": "switch_endpoint", "status": "ok"}
    path = store.append(record)
    assert path.exists()
    assert "switch_endpoint" in path.read_text(encoding="utf-8")
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/safety/test_history_store.py::test_history_store_writes_json_record -v`  
Expected: FAIL with missing class

**Step 3: Write minimal implementation**

```python
# src/aet/safety/history.py
import json
from pathlib import Path
from datetime import datetime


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
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/safety/test_history_store.py::test_history_store_writes_json_record -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/aet/safety/history.py src/aet/adapters/codex.py tests/safety/test_history_store.py
git commit -m "feat: add persistent operation history store"
```

### Task 6: ProbeRunner Timeout/Retry/Error Normalize

**Files:**
- Create: `src/aet/probes/errors.py`
- Create: `src/aet/probes/runner.py`
- Create: `tests/probes/test_probe_runner.py`

**Step 1: Write the failing test**

```python
# tests/probes/test_probe_runner.py
from aet.probes.runner import normalize_exception


def test_normalize_timeout_error():
    err = TimeoutError("read timed out")
    out = normalize_exception(err)
    assert out["code"] == "NETWORK_ERROR"
    assert out["kind"] == "TIMEOUT"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/probes/test_probe_runner.py::test_normalize_timeout_error -v`  
Expected: FAIL with missing function

**Step 3: Write minimal implementation**

```python
# src/aet/probes/runner.py
def normalize_exception(exc: Exception) -> dict:
    msg = str(exc).lower()
    if "timed out" in msg or isinstance(exc, TimeoutError):
        return {"code": "NETWORK_ERROR", "kind": "TIMEOUT", "message": str(exc)}
    return {"code": "INTERNAL_ERROR", "kind": "UNKNOWN", "message": str(exc)}
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/probes/test_probe_runner.py::test_normalize_timeout_error -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/aet/probes/errors.py src/aet/probes/runner.py tests/probes/test_probe_runner.py
git commit -m "feat: add probe runner error normalization for network failures"
```

### Task 7: Protocol Probe Suite + Audit Report

**Files:**
- Create: `src/aet/probes/suite.py`
- Create: `src/aet/probes/report.py`
- Create: `tests/probes/test_audit_report.py`
- Modify: `src/aet/server.py`

**Step 1: Write the failing test**

```python
# tests/probes/test_audit_report.py
from aet.probes.report import summarize_report


def test_report_marks_red_on_protocol_failure():
    report = summarize_report(
        [{"name": "tool_call_sequence", "status": "fail", "code": "PROTOCOL_ERROR"}]
    )
    assert report["overall"] == "red"
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/probes/test_audit_report.py::test_report_marks_red_on_protocol_failure -v`  
Expected: FAIL with missing function/module

**Step 3: Write minimal implementation**

```python
# src/aet/probes/report.py
def summarize_report(results: list[dict]) -> dict:
    if any(r.get("status") == "fail" for r in results):
        overall = "red"
    elif any(r.get("status") == "warn" for r in results):
        overall = "yellow"
    else:
        overall = "green"
    return {"overall": overall, "results": results}
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/probes/test_audit_report.py::test_report_marks_red_on_protocol_failure -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/aet/probes/suite.py src/aet/probes/report.py src/aet/server.py tests/probes/test_audit_report.py
git commit -m "feat: add protocol probe suite and traffic-light audit summary"
```

### Task 8: Orchestrator Flow + End-to-End Contract Tests

**Files:**
- Create: `src/aet/orchestrator.py`
- Create: `tests/integration/test_e2e_workflow.py`
- Modify: `src/aet/server.py`

**Step 1: Write the failing test**

```python
# tests/integration/test_e2e_workflow.py
from aet.orchestrator import build_switch_plan


def test_switch_plan_enforces_dry_run_then_confirm():
    plan = build_switch_plan(dry_run=True, confirm_token=None)
    assert plan["allowed_apply"] is False
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/integration/test_e2e_workflow.py::test_switch_plan_enforces_dry_run_then_confirm -v`  
Expected: FAIL with missing module/function

**Step 3: Write minimal implementation**

```python
# src/aet/orchestrator.py
def build_switch_plan(dry_run: bool, confirm_token: str | None) -> dict:
    if dry_run:
        return {"allowed_apply": False, "reason": "dry_run_only"}
    return {"allowed_apply": bool(confirm_token), "reason": "confirm_required"}
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/integration/test_e2e_workflow.py::test_switch_plan_enforces_dry_run_then_confirm -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add src/aet/orchestrator.py src/aet/server.py tests/integration/test_e2e_workflow.py
git commit -m "feat: add orchestrator safety gate and e2e workflow contract"
```

### Task 9: Verification Gate Before Completion

**Files:**
- Modify: `README.md` (if absent, create minimal quickstart)
- Modify: `docs/plans/2026-03-08-aet-v01-design.md`
- Modify: `docs/plans/2026-03-08-aet-v01-implementation.md`

**Step 1: Write the failing test**

```python
# tests/test_docs_presence.py
from pathlib import Path


def test_required_docs_exist():
    assert Path("README.md").exists()
    assert Path("docs/plans/2026-03-08-aet-v01-design.md").exists()
```

**Step 2: Run test to verify it fails**

Run: `pytest tests/test_docs_presence.py::test_required_docs_exist -v`  
Expected: FAIL if README is missing

**Step 3: Write minimal implementation**

```markdown
# README.md

## AET v0.1
- MCP tools: scan_active_routes / run_protocol_audit / switch_endpoint
- Safety: dry-run, confirm token, backup, history
```

**Step 4: Run test to verify it passes**

Run: `pytest tests/test_docs_presence.py::test_required_docs_exist -v`  
Expected: PASS

**Step 5: Commit**

```bash
git add README.md docs/plans/2026-03-08-aet-v01-design.md docs/plans/2026-03-08-aet-v01-implementation.md tests/test_docs_presence.py
git commit -m "docs: add quickstart and completion verification artifacts"
```

## Final Verification Checklist

1. Run: `pytest -q`  
Expected: all tests pass
2. Run: `python -m aet.server --help` (or entrypoint command)  
Expected: CLI/help exits 0
3. Run: one manual dry-run of `switch_endpoint` on temp config  
Expected: no write without confirm token, backup/history generated only on apply

## Execution Log (2026-03-08)
- Executed Task 1 to Task 9 with test-first workflow and per-task verification.

