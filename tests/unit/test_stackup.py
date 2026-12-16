"""Tests for the 1D stack-up engine.

Reference stack (axial gap of a shaft assembly), worked by hand:

    Housing   50.00 ±0.10        +1
    Shaft     30.00 ±0.05        -1
    Spacer    10.00 +0.10/-0.00  -1   (mean 10.05, half tol 0.05)
    Bearing    9.80 ±0.04        -1

    Nominal gap = 50 - 30 - 10 - 9.8        = 0.20
    Mean gap    = 50 - 30 - 10.05 - 9.8     = 0.15
    Worst case  = 0.15 ± (0.10+0.05+0.05+0.04) = 0.15 ± 0.24 -> [-0.09, 0.39]
    RSS         = sqrt(0.10² + 0.05² + 0.05² + 0.04²) = sqrt(0.0166) = 0.128841
    sigma       = 0.128841 / 3 = 0.042947
    Spec 0.00 .. 0.30: Cp = 0.30 / (6 sigma) = 1.16423, Cpk = 0.15 / (3 sigma) = 1.16423
    Fraction out (normal) = 2 * Phi(-0.15 / sigma) = 4.782e-4
"""

import math

import numpy as np
import pytest

from openvariation import Dimension, Stack

SIGMA = math.sqrt(0.0166) / 3


@pytest.fixture
def dims():
    return [
        Dimension("Housing", 50.00, upper=0.10, lower=-0.10, direction=+1),
        Dimension("Shaft", 30.00, upper=0.05, lower=-0.05, direction=-1),
        Dimension("Spacer", 10.00, upper=0.10, lower=0.00, direction=-1),
        Dimension("Bearing", 9.80, upper=0.04, lower=-0.04, direction=-1),
    ]


@pytest.fixture
def stack(dims):
    return Stack("Axial gap", dims, lsl=0.0, usl=0.30)


# ----------------------------------------------------------------------
# Construction
# ----------------------------------------------------------------------
def test_empty_stack_raises():
    with pytest.raises(ValueError):
        Stack("Empty", [])


def test_lsl_above_usl_raises(dims):
    with pytest.raises(ValueError):
        Stack("Bad", dims, lsl=1.0, usl=0.0)


def test_accepts_any_sequence(dims):
    s = Stack("Gap", tuple(dims))
    assert len(s.dimensions) == 4


# ----------------------------------------------------------------------
# Nominal and mean
# ----------------------------------------------------------------------
def test_nominal(stack):
    assert stack.nominal == pytest.approx(0.20)


def test_mean_includes_asymmetric_shift(stack):
    assert stack.mean == pytest.approx(0.15)


# ----------------------------------------------------------------------
# Worst case
# ----------------------------------------------------------------------
def test_worst_case_limits(stack):
    r = stack.worst_case()
    assert r.method == "worst_case"
    assert r.mean == pytest.approx(0.15)
    assert r.lower == pytest.approx(-0.09)
    assert r.upper == pytest.approx(0.39)
    assert r.range == pytest.approx(0.48)
    assert r.std is None and r.cp is None and r.cpk is None


def test_worst_case_fails_spec(stack):
    assert stack.worst_case().meets_spec is False


def test_worst_case_meets_wide_spec(dims):
    assert Stack("Gap", dims, lsl=-0.1, usl=0.4).worst_case().meets_spec is True


def test_meets_spec_none_without_limits(dims):
    assert Stack("Gap", dims).worst_case().meets_spec is None


# ----------------------------------------------------------------------
# RSS
# ----------------------------------------------------------------------
def test_rss_limits(stack):
    r = stack.rss()
    assert r.std == pytest.approx(SIGMA)
    assert r.lower == pytest.approx(0.15 - math.sqrt(0.0166))
    assert r.upper == pytest.approx(0.15 + math.sqrt(0.0166))


def test_rss_capability(stack):
    r = stack.rss()
    assert r.cp == pytest.approx(1.164226, rel=1e-5)
    assert r.cpk == pytest.approx(1.164226, rel=1e-5)
    assert r.fraction_out == pytest.approx(4.782039e-4, rel=1e-5)
    assert r.ppm_out == pytest.approx(478.2039, rel=1e-5)


def test_rss_is_narrower_than_worst_case(stack):
    assert stack.rss().range < stack.worst_case().range


def test_rss_sigma_level(dims):
    # With 6 sigma per tolerance, sigma halves but limits are at 6 sigma,
    # so the reported limits are the same.
    s = Stack("Gap", dims)
    r6 = s.rss(sigma_level=6)
    assert r6.std == pytest.approx(SIGMA / 2)
    assert r6.lower == pytest.approx(s.rss().lower)


def test_rss_bad_sigma_level(stack):
    with pytest.raises(ValueError):
        stack.rss(sigma_level=0)


def test_rss_one_sided_spec(dims):
    r = Stack("Gap", dims, usl=0.30).rss()
    assert r.cp is None
    assert r.cpk == pytest.approx(1.164226, rel=1e-5)
    assert r.fraction_out == pytest.approx(2.391020e-4, rel=1e-5)


def test_rss_no_spec(dims):
    r = Stack("Gap", dims).rss()
    assert r.cp is None and r.cpk is None and r.fraction_out is None


def test_rss_off_centre_cpk(dims):
    # Shift the spec up by 0.05: Cp unchanged, Cpk uses the near side (LSL).
    r = Stack("Gap", dims, lsl=0.05, usl=0.35).rss()
    assert r.cp == pytest.approx(1.164226, rel=1e-5)
    assert r.cpk == pytest.approx(0.10 / (3 * SIGMA))


def test_zero_tolerance_stack():
    s = Stack("Fixed", [Dimension("Block", 25.0, 0.0, 0.0)], lsl=24.0, usl=26.0)
    r = s.rss()
    assert r.std == 0.0
    assert r.cp == math.inf and r.cpk == math.inf
    assert r.fraction_out == 0.0
    assert s.monte_carlo(n=100, seed=0).fraction_out == 0.0


# ----------------------------------------------------------------------
# Monte Carlo
# ----------------------------------------------------------------------
def test_monte_carlo_normal_matches_rss(stack):
    r = stack.monte_carlo(n=400_000, seed=1)
    assert r.method == "monte_carlo"
    assert r.samples.shape == (400_000,)
    assert r.mean == pytest.approx(0.15, abs=5e-4)
    assert r.std == pytest.approx(SIGMA, rel=0.01)
    assert r.cp == pytest.approx(1.164226, rel=0.02)
    assert r.lower == pytest.approx(stack.rss().lower, abs=0.005)
    assert r.upper == pytest.approx(stack.rss().upper, abs=0.005)
    assert r.fraction_out == pytest.approx(4.782e-4, rel=0.25)


def test_monte_carlo_uniform_std(stack):
    r = stack.monte_carlo(n=400_000, distribution="uniform", seed=2)
    assert r.std == pytest.approx(math.sqrt(0.0166 / 3), rel=0.01)
    # Uniform samples never leave the worst-case band.
    wc = stack.worst_case()
    assert r.samples.min() >= wc.lower and r.samples.max() <= wc.upper


def test_monte_carlo_triangular_std(stack):
    r = stack.monte_carlo(n=400_000, distribution="triangular", seed=3)
    assert r.std == pytest.approx(math.sqrt(0.0166 / 6), rel=0.01)


def test_monte_carlo_is_reproducible(stack):
    a = stack.monte_carlo(n=1000, seed=42)
    b = stack.monte_carlo(n=1000, seed=42)
    np.testing.assert_array_equal(a.samples, b.samples)


def test_monte_carlo_accepts_generator(stack):
    r = stack.monte_carlo(n=1000, seed=np.random.default_rng(7))
    assert r.samples.shape == (1000,)


def test_monte_carlo_bad_inputs(stack):
    with pytest.raises(ValueError):
        stack.monte_carlo(n=1)
    with pytest.raises(ValueError):
        stack.monte_carlo(distribution="lognormal")
    with pytest.raises(ValueError):
        stack.monte_carlo(sigma_level=-1)


# ----------------------------------------------------------------------
# Contributors
# ----------------------------------------------------------------------
def test_contributions(stack):
    c = stack.contributions()
    assert c[0].name == "Housing"
    assert c[-1].name == "Bearing"
    by_name = {x.name: x for x in c}
    assert by_name["Housing"].worst_case_pct == pytest.approx(100 * 0.10 / 0.24)
    assert by_name["Housing"].rss_pct == pytest.approx(100 * 0.01 / 0.0166)
    assert by_name["Bearing"].rss_pct == pytest.approx(100 * 0.0016 / 0.0166)
    assert by_name["Spacer"].direction == -1
    assert sum(x.worst_case_pct for x in c) == pytest.approx(100.0)
    assert sum(x.rss_pct for x in c) == pytest.approx(100.0)


def test_contributions_zero_tolerance():
    c = Stack("Fixed", [Dimension("Block", 25.0, 0.0, 0.0)]).contributions()
    assert c[0].worst_case_pct == 0.0 and c[0].rss_pct == 0.0


# ----------------------------------------------------------------------
# Report
# ----------------------------------------------------------------------
def test_summary(stack):
    text = stack.summary(n=10_000, seed=0)
    assert "Axial gap" in text
    for word in ("worst_case", "rss", "monte_carlo", "Housing", "Bearing"):
        assert word in text
