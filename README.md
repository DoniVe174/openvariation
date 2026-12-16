# openvariation
Open-source 3D GD&amp;T-aware tolerance and variation analysis for mechanical assemblies. Worst case, RSS and Monte Carlo stack-ups, contributor ranking and tolerance allocation. Python.


# OpenVariation

**Open-source 3D tolerance and variation analysis for mechanical assemblies.**

> 🚧 **Status: early development (Phase 0: project setup).** Nothing is usable yet.
> First release, v0.1.0 (a 1D statistical stack-up engine), is planned for early January 2027.

## What it will do

OpenVariation will predict how part tolerances add up in an assembly. It reads a
STEP assembly and a GD&T specification, then estimates the variation of key
assembly requirements (gaps, clearances, alignments).

Planned capabilities:

- 1D tolerance stack-ups: worst case, RSS (root sum square) and Monte Carlo
- Process capability (Cp, Cpk) and contributor ranking
- 3D GD&T-aware analysis using small-displacement torsors
- Tolerance allocation optimization
- A mechanism module that predicts robot-arm end-effector error from part tolerances

## Quick start (1D stack-up engine, in progress)

```bash
pip install -e ".[dev]"
pytest
```

```python
from openvariation import Dimension, Stack

gap = Stack("Axial gap", [
    Dimension("Housing", 50.00, upper=0.10, lower=-0.10, direction=+1),
    Dimension("Shaft",   30.00, upper=0.05, lower=-0.05, direction=-1),
    Dimension("Spacer",  10.00, upper=0.10, lower=0.00,  direction=-1),
    Dimension("Bearing",  9.80, upper=0.04, lower=-0.04, direction=-1),
], lsl=0.0, usl=0.30)

gap.worst_case()          # absolute limits: -0.09 .. 0.39
gap.rss()                 # statistical limits, Cp/Cpk, predicted PPM out
gap.monte_carlo(seed=0)   # normal, uniform or triangular part distributions
gap.contributions()       # ranked share of the variation per dimension
print(gap.summary())      # plain-text report of all of the above
```

Statistical methods assume each tolerance is ±3σ of a centred process
(`sigma_level=3`), and report stack limits at the same sigma level.

## Why

3D tolerance analysis usually needs commercial tools such as CETOL or 3DCS.
Many engineers fall back on 1D spreadsheets, and existing open-source tools
are 1D only. OpenVariation aims to fill that gap for rigid parts and a defined
GD&T subset.

## Scope

**In scope for v1.0:** rigid parts, a defined subset of ASME Y14.5 GD&T,
tolerances entered by hand in YAML.

**Out of scope for v1.0:** full Y14.5 semantics, datum-shift rules, composite
tolerances, and flexible or sheet-metal parts. OpenVariation is not a
replacement for commercial tools.

## Roadmap

| Version | Target   | Contents                                          |
|---------|----------|---------------------------------------------------|
| v0.1.0  | Day 30   | 1D statistical engine (worst case, RSS, Monte Carlo) |
| v0.5.0  | Week 21  | MVP: 3D GD&T analysis on STEP assemblies          |
| v1.0.0  | Week 38  | Validated release with GUI                        |

## Validation

Results will be checked against textbook benchmarks, NIST test models, and
3D-printed parts that are measured physically. Every check will be published
as a verification record.

## License

[Apache License 2.0](LICENSE)
