from aet.core.routing import resolve_effective_route


def test_precedence_env_over_workspace_over_global():
    sources = {
        "global": "https://global.example/v1",
        "workspace": "https://workspace.example/v1",
        "env": "https://env.example/v1",
    }
    out = resolve_effective_route(sources)
    assert out == "https://env.example/v1"
