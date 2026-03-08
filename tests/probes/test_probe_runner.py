from aet.probes.runner import normalize_exception


def test_normalize_timeout_error():
    err = TimeoutError("read timed out")
    out = normalize_exception(err)
    assert out["code"] == "NETWORK_ERROR"
    assert out["kind"] == "TIMEOUT"
