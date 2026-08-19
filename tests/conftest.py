from pathlib import Path

import pytest

from web_quality_gate.loader import load_workspace


@pytest.fixture
def data_dir() -> Path:
    return Path(__file__).parents[1] / "data"


@pytest.fixture
def workspace(data_dir):
    return load_workspace(data_dir)
