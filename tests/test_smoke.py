from importlib.metadata import version

import openvariation


def test_version_matches_package_metadata():
    # Catches a version bump made in pyproject.toml but not in __init__.py.
    # Needs a fresh `pip install -e .` after changing the version.
    assert openvariation.__version__ == version("openvariation")
