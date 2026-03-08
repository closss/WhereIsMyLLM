from pathlib import Path


def test_required_docs_exist():
    assert Path("README.md").exists()
    assert Path("docs/plans/2026-03-08-aet-v01-design.md").exists()
