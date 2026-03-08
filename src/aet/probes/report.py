def summarize_report(results: list[dict]) -> dict:
    if any(r.get("status") == "fail" for r in results):
        overall = "red"
    elif any(r.get("status") == "warn" for r in results):
        overall = "yellow"
    else:
        overall = "green"
    return {"overall": overall, "results": results}
