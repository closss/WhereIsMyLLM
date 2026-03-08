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
