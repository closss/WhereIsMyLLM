def resolve_effective_route(sources: dict[str, str | None]) -> str | None:
    for key in ("env", "workspace", "global"):
        value = sources.get(key)
        if value:
            return value
    return None
