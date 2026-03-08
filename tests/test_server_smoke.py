from aet.server import list_tool_names


def test_mcp_tool_names():
    assert list_tool_names() == [
        "scan_active_routes",
        "run_protocol_audit",
        "switch_endpoint",
    ]
