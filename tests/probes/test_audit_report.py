from aet.probes.report import summarize_report


def test_report_marks_red_on_protocol_failure():
    report = summarize_report(
        [{"name": "tool_call_sequence", "status": "fail", "code": "PROTOCOL_ERROR"}]
    )
    assert report["overall"] == "red"
