def normalize_exception(exc: Exception) -> dict:
    msg = str(exc).lower()
    if "timed out" in msg or isinstance(exc, TimeoutError):
        return {"code": "NETWORK_ERROR", "kind": "TIMEOUT", "message": str(exc)}
    return {"code": "INTERNAL_ERROR", "kind": "UNKNOWN", "message": str(exc)}
