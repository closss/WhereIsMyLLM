def build_switch_plan(dry_run: bool, confirm_token: str | None) -> dict:
    if dry_run:
        return {"allowed_apply": False, "reason": "dry_run_only"}
    return {"allowed_apply": bool(confirm_token), "reason": "confirm_required"}
