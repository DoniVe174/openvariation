"""Tests for the Dimension data model."""

import pytest

from openvariation.model.dimension import Dimension


def test_symmetric_tolerance():
    # Housing 50.00 ±0.10 from Assignment 1
    d = Dimension("Housing", 50.00, upper=0.10, lower=-0.10, direction=1)
    assert d.mean == pytest.approx(50.00)
    assert d.half_tol == pytest.approx(0.10)


def test_asymmetric_tolerance():
    # Spacer 10.00 +0.10 / -0.00 from Assignment 1
    d = Dimension("Spacer", 10.00, upper=0.10, lower=0.00, direction=-1)
    assert d.mean == pytest.approx(10.05)
    assert d.half_tol == pytest.approx(0.05)


def test_both_deviations_negative():
    # A shaft 20.00 -0.02 / -0.05: always slightly undersize
    d = Dimension("Shaft", 20.00, upper=-0.02, lower=-0.05)
    assert d.mean == pytest.approx(19.965)
    assert d.half_tol == pytest.approx(0.015)


def test_zero_tolerance():
    d = Dimension("Gauge block", 25.00, upper=0.0, lower=0.0)
    assert d.mean == pytest.approx(25.00)
    assert d.half_tol == pytest.approx(0.0)


def test_upper_below_lower_raises():
    with pytest.raises(ValueError):
        Dimension("Bad", 10.0, upper=-0.1, lower=0.1)


def test_bad_direction_raises():
    with pytest.raises(ValueError):
        Dimension("Bad", 10.0, upper=0.1, lower=-0.1, direction=0)