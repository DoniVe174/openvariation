"""Validation against closed-form results.

Each test matches a verification record in ``docs/verification/``. Reference
values are computed here from textbook formulas, independently of the engine
code, and Monte Carlo estimates must fall within 5 binomial standard errors.
"""

import math

import pytest

from openvariation import Dimension, Stack

N = 400_000


def within_binomial(estimate: float, exact: float, n: int = N, k: float = 5.0) -> bool:
    """True if a sampled fraction is within k standard errors of the exact one."""
    se = math.sqrt(exact * (1 - exact) / n)
    return abs(estimate - exact) <= k * se


def irwin_hall_cdf(x: float, n: int) -> float:
    """CDF of the sum of n independent U(0, 1) variables."""
    if x <= 0:
        return 0.0
    if x >= n:
        return 1.0
    total = sum((-1) ** k * math.comb(n, k) * (x - k) ** n for k in range(math.floor(x) + 1))
    return total / math.factorial(n)


def normal_sf(z: float) -> float:
    """P(Z > z) for a standard normal variable."""
    return 0.5 * math.erfc(z / math.sqrt(2))


# ----------------------------------------------------------------------
# VR-001: worst case and RSS against a hand calculation
# ----------------------------------------------------------------------
def test_vr001_worst_case_and_rss_hand_calculation():
    s = Stack("Axial gap", [
        Dimension("Housing", 50.00, 0.10, -0.10, +1),
        Dimension("Shaft", 30.00, 0.05, -0.05, -1),
        Dimension("Spacer", 10.00, 0.10, 0.00, -1),
        Dimension("Bearing", 9.80, 0.04, -0.04, -1),
    ], lsl=0.0, usl=0.30)
    wc, rss = s.worst_case(), s.rss()
    assert (wc.lower, wc.upper) == (pytest.approx(-0.09), pytest.approx(0.39))
    t_rss = math.sqrt(0.10**2 + 0.05**2 + 0.05**2 + 0.04**2)
    assert rss.lower == pytest.approx(0.15 - t_rss)
    assert rss.upper == pytest.approx(0.15 + t_rss)
    sigma = t_rss / 3
    assert rss.cp == pytest.approx(0.30 / (6 * sigma))
    assert rss.fraction_out == pytest.approx(2 * normal_sf(0.15 / sigma))


# ----------------------------------------------------------------------
# VR-002: sum of uniform parts against the Irwin-Hall distribution
# ----------------------------------------------------------------------
@pytest.mark.parametrize("n_parts, seed", [(3, 11), (4, 12), (6, 13)])
def test_vr002_uniform_sum_matches_irwin_hall(n_parts, seed):
    h, a = 0.1, 0.2  # each part ±h, spec ±a around the mean
    s = Stack("Uniform sum", [Dimension(f"P{i}", 10.0, h, -h) for i in range(n_parts)],
              lsl=10.0 * n_parts - a, usl=10.0 * n_parts + a)
    r = s.monte_carlo(n=N, distribution="uniform", seed=seed)
    # Part = h * (2U - 1), so S - mean = h * (2 * sum(U) - n). |S - mean| > a
    # means sum(U) < (n - a/h) / 2 or > (n + a/h) / 2; the two tails are equal.
    exact = 2 * irwin_hall_cdf((n_parts - a / h) / 2, n_parts)
    assert within_binomial(r.fraction_out, exact)
    assert r.std == pytest.approx(h * math.sqrt(n_parts / 3), rel=0.01)


# ----------------------------------------------------------------------
# VR-003: triangular distributions, single part and a two-part convolution
# ----------------------------------------------------------------------
def test_vr003_single_triangular_part_tail():
    h, a = 0.1, 0.05
    s = Stack("Tri", [Dimension("P", 10.0, h, -h, direction=-1)], lsl=-10.0 - a, usl=-10.0 + a)
    r = s.monte_carlo(n=N, distribution="triangular", seed=21)
    assert within_binomial(r.fraction_out, (1 - a / h) ** 2)


def test_vr003_two_uniform_parts_give_triangle():
    # The sum of two equal uniforms on ±h is triangular on ±2h.
    h, a = 0.1, 0.1
    s = Stack("Two uniforms", [Dimension("A", 5.0, h, -h), Dimension("B", 5.0, h, -h)],
              lsl=10.0 - a, usl=10.0 + a)
    r = s.monte_carlo(n=N, distribution="uniform", seed=22)
    assert within_binomial(r.fraction_out, (1 - a / (2 * h)) ** 2)


# ----------------------------------------------------------------------
# VR-004: normal Monte Carlo tail against the exact normal tail
# ----------------------------------------------------------------------
def test_vr004_normal_tail():
    # RSS of 0.3 and 0.4 is 0.5, so sigma = 0.5 / 3; USL at mean + 2 sigma.
    sigma = 0.5 / 3
    s = Stack("Normal", [Dimension("A", 20.0, 0.3, -0.3), Dimension("B", 10.0, 0.4, -0.4, -1)],
              usl=10.0 + 2 * sigma)
    exact = normal_sf(2.0)  # 0.02275
    assert s.rss().fraction_out == pytest.approx(exact)
    r = s.monte_carlo(n=N, seed=31)
    assert within_binomial(r.fraction_out, exact)
    assert r.cpk == pytest.approx(2 / 3, rel=0.01)
