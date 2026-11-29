"""The package imports and exposes its public surface."""

import em_project


def test_public_api_is_importable() -> None:
    for name in em_project.__all__:
        assert hasattr(em_project, name), f"{name} is exported but missing"
