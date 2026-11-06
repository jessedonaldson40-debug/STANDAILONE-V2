"""Tests for the controlled StandAIlone V2 runtime environment."""

import sys

import standailone


def test_python_runtime_is_314() -> None:
    """Verify the controlled runtime uses Python 3.14."""
    assert sys.version_info.major == 3
    assert sys.version_info.minor == 14


def test_package_identity() -> None:
    """Verify the StandAIlone package can be imported."""
    assert standailone.__version__ == "0.1.0"
