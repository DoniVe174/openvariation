"""Tests for the command-line interface."""

import subprocess
import sys
from pathlib import Path

import pytest

from openvariation import __version__
from openvariation.cli import main

EXAMPLE = str(Path(__file__).parents[2] / "examples" / "axial_gap.yaml")


def test_analyze_prints_report(capsys):
    assert main(["analyze", EXAMPLE, "-n", "5000", "--seed", "0"]) == 0
    out = capsys.readouterr().out
    assert "Stack: Axial gap" in out
    assert "worst_case" in out and "rss" in out and "monte_carlo" in out
    assert "Housing internal length" in out


def test_analyze_is_reproducible_with_seed(capsys):
    main(["analyze", EXAMPLE, "-n", "2000", "--seed", "5", "-d", "uniform"])
    first = capsys.readouterr().out
    main(["analyze", EXAMPLE, "-n", "2000", "--seed", "5", "-d", "uniform"])
    assert capsys.readouterr().out == first


def test_missing_file(capsys):
    assert main(["analyze", "does_not_exist.yaml"]) == 2
    assert "file not found" in capsys.readouterr().err


def test_bad_file(tmp_path, capsys):
    bad = tmp_path / "bad.yaml"
    bad.write_text("name: Gap\n", encoding="utf-8")
    assert main(["analyze", str(bad)]) == 2
    assert "missing 'dimensions'" in capsys.readouterr().err


def test_bad_option(capsys):
    assert main(["analyze", EXAMPLE, "-n", "1"]) == 2
    assert "n must be at least 2" in capsys.readouterr().err


def test_version(capsys):
    with pytest.raises(SystemExit) as info:
        main(["--version"])
    assert info.value.code == 0
    assert __version__ in capsys.readouterr().out


def test_python_dash_m():
    result = subprocess.run(
        [sys.executable, "-m", "openvariation", "analyze", EXAMPLE, "-n", "1000", "--seed", "0"],
        capture_output=True, text=True, check=True,
    )
    assert "Stack: Axial gap" in result.stdout
