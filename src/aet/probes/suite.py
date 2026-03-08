from collections.abc import Callable


def run_probe_suite(probes: list[Callable[[], dict]]) -> list[dict]:
    return [probe() for probe in probes]
