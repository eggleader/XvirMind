from pathlib import Path


def test_registry_exists():
    assert Path("pipelines/registry.yaml").exists()
