"""1D tolerance stack-up engine: worst case, RSS and Monte Carlo.

A stack is a chain of toleranced dimensions that add up to one assembly
result, such as a gap. Each dimension contributes ``direction * size``,
where ``direction`` is +1 or -1 (see :class:`~openvariation.model.dimension.Dimension`).

Conventions
-----------
* Every dimension is treated as centred on the middle of its tolerance zone
  (``Dimension.mean``), so asymmetric tolerances shift the stack mean.
* For statistical methods, a dimension's half tolerance is taken to be
  ``sigma_level`` standard deviations (by default 3, so the tolerance zone
  covers +/-3 sigma of a normal process, i.e. Cp = 1 for each part).
* Stack limits for the statistical methods are reported at the same
  ``sigma_level``: ``mean +/- sigma_level * std``.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Literal

import numpy as np

from openvariation.model.dimension import Dimension

Distribution = Literal["normal", "uniform", "triangular"]


@dataclass(frozen=True)
class StackResult:
    """Outcome of one stack-up method.

    Attributes
    ----------
    method : str
        "worst_case", "rss" or "monte_carlo".
    mean : float
        Predicted mean of the stack result (mm).
    lower, upper : float
        Predicted lower and upper limits of the stack result (mm). For worst
        case these are absolute limits; for RSS and Monte Carlo they are the
        ``sigma_level`` limits.
    std : float or None
        Standard deviation of the result (mm); None for worst case.
    lsl, usl : float or None
        Spec limits of the result, copied from the stack.
    cp, cpk : float or None
        Process capability indices. ``cp`` needs both spec limits; ``cpk``
        needs at least one. None for worst case or when no limits are set.
    fraction_out : float or None
        Predicted fraction of assemblies outside the spec limits: from the
        normal distribution for RSS, counted from the samples for Monte Carlo.
    samples : numpy.ndarray or None
        Simulated stack results (Monte Carlo only).
    """

    method: str
    mean: float
    lower: float
    upper: float
    std: float | None = None
    lsl: float | None = None
    usl: float | None = None
    cp: float | None = None
    cpk: float | None = None
    fraction_out: float | None = None
    samples: np.ndarray | None = field(default=None, repr=False, compare=False)

    @property
    def range(self) -> float:
        """Width between the lower and upper limits (mm)."""
        return self.upper - self.lower

    @property
    def meets_spec(self) -> bool | None:
        """True if [lower, upper] lies inside the spec limits.

        None if the stack has no spec limits.
        """
        if self.lsl is None and self.usl is None:
            return None
        ok_low = self.lsl is None or self.lower >= self.lsl
        ok_high = self.usl is None or self.upper <= self.usl
        return ok_low and ok_high

    @property
    def ppm_out(self) -> float | None:
        """``fraction_out`` in parts per million."""
        return None if self.fraction_out is None else self.fraction_out * 1e6


@dataclass(frozen=True)
class Contributor:
    """How much one dimension contributes to the stack variation.

    Attributes
    ----------
    name : str
        Name of the dimension.
    direction : int
        +1 or -1, the sensitivity of the result to this dimension.
    half_tol : float
        Half the tolerance zone of the dimension (mm).
    worst_case_pct : float
        Share of the worst-case range, in percent (linear in half_tol).
    rss_pct : float
        Share of the RSS variance, in percent (quadratic in half_tol).
    """

    name: str
    direction: int
    half_tol: float
    worst_case_pct: float
    rss_pct: float


def _normal_cdf(x: float) -> float:
    return 0.5 * (1.0 + math.erf(x / math.sqrt(2.0)))


class Stack:
    """A 1D tolerance stack.

    Parameters
    ----------
    name : str
        Label for the stack result, e.g. "Bearing axial gap".
    dimensions : sequence of Dimension
        The chain of dimensions. Must not be empty.
    lsl, usl : float, optional
        Lower and upper spec limits for the result (mm).

    Examples
    --------
    >>> from openvariation import Dimension, Stack
    >>> stack = Stack("Gap", [
    ...     Dimension("Housing", 50.0, 0.10, -0.10, +1),
    ...     Dimension("Shaft", 49.8, 0.05, -0.05, -1),
    ... ], lsl=0.0)
    >>> round(stack.worst_case().lower, 3)
    0.05
    """

    def __init__(
        self,
        name: str,
        dimensions: Sequence[Dimension],
        lsl: float | None = None,
        usl: float | None = None,
    ) -> None:
        if len(dimensions) == 0:
            raise ValueError(f"{name}: a stack needs at least one dimension")
        if lsl is not None and usl is not None and lsl > usl:
            raise ValueError(f"{name}: lsl ({lsl}) is above usl ({usl})")
        self.name = name
        self.dimensions: tuple[Dimension, ...] = tuple(dimensions)
        self.lsl = lsl
        self.usl = usl

    def __repr__(self) -> str:
        return (
            f"Stack({self.name!r}, {len(self.dimensions)} dimensions, "
            f"lsl={self.lsl}, usl={self.usl})"
        )

    # ------------------------------------------------------------------
    # Basic sums
    # ------------------------------------------------------------------
    @property
    def nominal(self) -> float:
        """Result computed from nominal (drawing) sizes (mm)."""
        return sum(d.direction * d.nominal for d in self.dimensions)

    @property
    def mean(self) -> float:
        """Result computed from the centre of each tolerance zone (mm)."""
        return sum(d.direction * d.mean for d in self.dimensions)

    # ------------------------------------------------------------------
    # Capability helpers
    # ------------------------------------------------------------------
    def _capability(self, mean: float, std: float) -> tuple[float | None, float | None]:
        """Return (cp, cpk) for a normal result with this mean and std."""
        if self.lsl is None and self.usl is None:
            return None, None
        if std == 0.0:
            inside = (self.lsl is None or mean >= self.lsl) and (
                self.usl is None or mean <= self.usl
            )
            value = math.inf if inside else -math.inf
            cp = math.inf if self.lsl is not None and self.usl is not None else None
            return cp, value
        cp = None
        if self.lsl is not None and self.usl is not None:
            cp = (self.usl - self.lsl) / (6.0 * std)
        sides = []
        if self.usl is not None:
            sides.append((self.usl - mean) / (3.0 * std))
        if self.lsl is not None:
            sides.append((mean - self.lsl) / (3.0 * std))
        return cp, min(sides)

    def _normal_fraction_out(self, mean: float, std: float) -> float | None:
        if self.lsl is None and self.usl is None:
            return None
        if std == 0.0:
            inside = (self.lsl is None or mean >= self.lsl) and (
                self.usl is None or mean <= self.usl
            )
            return 0.0 if inside else 1.0
        below = 0.0 if self.lsl is None else _normal_cdf((self.lsl - mean) / std)
        above = 0.0 if self.usl is None else 1.0 - _normal_cdf((self.usl - mean) / std)
        return below + above

    # ------------------------------------------------------------------
    # Methods
    # ------------------------------------------------------------------
    def worst_case(self) -> StackResult:
        """Arithmetic worst case: every dimension at its worst limit at once."""
        half = sum(d.half_tol for d in self.dimensions)
        mean = self.mean
        return StackResult(
            method="worst_case",
            mean=mean,
            lower=mean - half,
            upper=mean + half,
            lsl=self.lsl,
            usl=self.usl,
        )

    def rss(self, sigma_level: float = 3.0) -> StackResult:
        """Root sum square: dimensions vary independently and normally.

        Parameters
        ----------
        sigma_level : float
            Number of standard deviations each half tolerance represents,
            and at which the stack limits are reported. Default 3.
        """
        if sigma_level <= 0:
            raise ValueError(f"sigma_level must be positive, got {sigma_level}")
        std = math.sqrt(sum((d.half_tol / sigma_level) ** 2 for d in self.dimensions))
        mean = self.mean
        cp, cpk = self._capability(mean, std)
        return StackResult(
            method="rss",
            mean=mean,
            lower=mean - sigma_level * std,
            upper=mean + sigma_level * std,
            std=std,
            lsl=self.lsl,
            usl=self.usl,
            cp=cp,
            cpk=cpk,
            fraction_out=self._normal_fraction_out(mean, std),
        )

    def sample(
        self,
        n: int = 100_000,
        distribution: Distribution = "normal",
        sigma_level: float = 3.0,
        seed: int | np.random.Generator | None = None,
    ) -> np.ndarray:
        """Draw ``n`` simulated stack results.

        Each dimension is sampled independently around its ``mean``:

        * ``"normal"``: std = half_tol / sigma_level (not truncated)
        * ``"uniform"``: flat over the tolerance zone
        * ``"triangular"``: peak at the mean, zero at the tolerance limits
        """
        if n < 2:
            raise ValueError(f"n must be at least 2, got {n}")
        if sigma_level <= 0:
            raise ValueError(f"sigma_level must be positive, got {sigma_level}")
        if distribution not in ("normal", "uniform", "triangular"):
            raise ValueError(f"unknown distribution {distribution!r}")
        rng = np.random.default_rng(seed)
        total = np.zeros(n)
        for d in self.dimensions:
            if d.half_tol == 0.0:
                values = np.full(n, d.mean)
            elif distribution == "normal":
                values = rng.normal(d.mean, d.half_tol / sigma_level, n)
            elif distribution == "uniform":
                values = rng.uniform(d.mean - d.half_tol, d.mean + d.half_tol, n)
            else:
                values = rng.triangular(d.mean - d.half_tol, d.mean, d.mean + d.half_tol, n)
            total += d.direction * values
        return total

    def monte_carlo(
        self,
        n: int = 100_000,
        distribution: Distribution = "normal",
        sigma_level: float = 3.0,
        seed: int | np.random.Generator | None = None,
    ) -> StackResult:
        """Monte Carlo simulation of the stack.

        The reported limits are the empirical percentiles that match
        +/- ``sigma_level`` of a normal distribution (0.135 % and 99.865 %
        for 3 sigma). Cp and Cpk use the sample mean and std. The fraction
        out of spec is counted directly from the samples.

        See :meth:`sample` for the meaning of the parameters.
        """
        samples = self.sample(n, distribution, sigma_level, seed)
        mean = float(samples.mean())
        std = float(samples.std(ddof=1))
        tail = _normal_cdf(-sigma_level) * 100.0
        lower, upper = np.percentile(samples, [tail, 100.0 - tail])
        cp, cpk = self._capability(mean, std)
        fraction_out = None
        if self.lsl is not None or self.usl is not None:
            out = np.zeros(n, dtype=bool)
            if self.lsl is not None:
                out |= samples < self.lsl
            if self.usl is not None:
                out |= samples > self.usl
            fraction_out = float(out.mean())
        return StackResult(
            method="monte_carlo",
            mean=mean,
            lower=float(lower),
            upper=float(upper),
            std=std,
            lsl=self.lsl,
            usl=self.usl,
            cp=cp,
            cpk=cpk,
            fraction_out=fraction_out,
            samples=samples,
        )

    # ------------------------------------------------------------------
    # Contributor ranking
    # ------------------------------------------------------------------
    def contributions(self) -> list[Contributor]:
        """Rank dimensions by their share of the stack variation.

        Sorted from the largest RSS share to the smallest. Percentages are
        zero for every dimension if the stack has no tolerance at all.
        """
        wc_total = sum(d.half_tol for d in self.dimensions)
        rss_total = sum(d.half_tol**2 for d in self.dimensions)
        result = [
            Contributor(
                name=d.name,
                direction=d.direction,
                half_tol=d.half_tol,
                worst_case_pct=100.0 * d.half_tol / wc_total if wc_total else 0.0,
                rss_pct=100.0 * d.half_tol**2 / rss_total if rss_total else 0.0,
            )
            for d in self.dimensions
        ]
        result.sort(key=lambda c: c.rss_pct, reverse=True)
        return result

    # ------------------------------------------------------------------
    # Report
    # ------------------------------------------------------------------
    def summary(
        self,
        n: int = 100_000,
        distribution: Distribution = "normal",
        sigma_level: float = 3.0,
        seed: int | np.random.Generator | None = None,
    ) -> str:
        """Plain-text report with all three methods and the contributors."""
        results = [
            self.worst_case(),
            self.rss(sigma_level),
            self.monte_carlo(n, distribution, sigma_level, seed),
        ]
        spec = f"LSL={_fmt(self.lsl)}  USL={_fmt(self.usl)}"
        lines = [
            f"Stack: {self.name}",
            f"Nominal {self.nominal:.4f}   Mean {self.mean:.4f}   {spec}",
            "",
            (
                f"{'Method':<12}{'Lower':>10}{'Upper':>10}{'Std':>9}"
                f"{'Cp':>8}{'Cpk':>8}{'PPM out':>11}"
            ),
        ]
        for r in results:
            lines.append(
                f"{r.method:<12}{r.lower:>10.4f}{r.upper:>10.4f}{_fmt(r.std, 4):>9}"
                f"{_fmt(r.cp, 2):>8}{_fmt(r.cpk, 2):>8}{_fmt(r.ppm_out, 1):>11}"
            )
        lines += ["", f"{'Contributor':<28}{'Dir':>4}{'+/-Tol':>9}{'WC %':>8}{'RSS %':>8}"]
        for c in self.contributions():
            lines.append(
                f"{c.name[:28]:<28}{c.direction:>+4d}{c.half_tol:>9.4f}"
                f"{c.worst_case_pct:>8.1f}{c.rss_pct:>8.1f}"
            )
        return "\n".join(lines)


def _fmt(value: float | None, digits: int = 4) -> str:
    if value is None:
        return "-"
    if math.isinf(value):
        return "inf" if value > 0 else "-inf"
    return f"{value:.{digits}f}"
