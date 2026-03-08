from aet.orchestrator import build_switch_plan


def test_switch_plan_enforces_dry_run_then_confirm():
    plan = build_switch_plan(dry_run=True, confirm_token=None)
    assert plan["allowed_apply"] is False
