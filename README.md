# OpenVariation

**Open-source 3D tolerance and variation analysis for mechanical assemblies.**

Worst case, RSS and Monte Carlo stack-ups, process capability, contributor
ranking and, later, GD&T-aware 3D analysis and tolerance allocation. Python.

> 🚧 **Status: v0.1.0, the 1D statistical stack-up engine.** 3D analysis is not
> available yet. Expect the API to change before v1.0.

## What it does today (v0.1.0)

- 1D tolerance stack-ups: worst case, RSS (root sum square) and Monte Carlo
  (normal, uniform or triangular part distributions)
- Process capability (Cp, Cpk) and predicted fraction out of spec (PPM)
- Contributor ranking (share of worst-case range and of RSS variance)
- Stacks defined in YAML and analysed from the command line or from Python

## Install

```bash
git clone https://github.com/DoniVe174/openvariation.git
cd openvariation
pip install -e ".[dev]"
pytest
```

Requires Python 3.12 or newer. A conda environment is provided in
`environment.yml`.

## Quick start

Describe the stack in YAML. Each dimension has a `direction` of +1 if making it
bigger makes the result bigger, and -1 if it makes the result smaller. Give
either a symmetric `tol` or signed `upper` and `lower` deviations.

```yaml
# examples/axial_gap.yaml
name: Axial gap
lsl: 0.00
usl: 0.30
dimensions:
  - {name: Housing internal length, nominal: 50.00, tol: 0.10, direction: +1}
  - {name: Shaft shoulder length,   nominal: 30.00, tol: 0.05, direction: -1}
  - {name: Spacer, nominal: 10.00, upper: 0.10, lower: 0.00,   direction: -1}
  - {name: Bearing width,           nominal:  9.80, tol: 0.04, direction: -1}
```

Analyse it from the command line:

```console
$ openvariation analyze examples/axial_gap.yaml --seed 0
```

The report lists the lower and upper limits, standard deviation, Cp, Cpk and
PPM out of spec for each method, followed by the contributor ranking. Run
`openvariation analyze --help` for the options (sample count, distribution,
sigma level, seed). `python -m openvariation` works too.

Or use the Python API:

```python
from openvariation import Dimension, Stack
from openvariation.io import load_stack

gap = load_stack("examples/axial_gap.yaml")
# or build it directly:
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

### Assumptions

- Each dimension is centred on the middle of its tolerance zone, so an
  asymmetric tolerance such as +0.10/-0.00 shifts the stack mean.
- Statistical methods treat each half tolerance as ±3σ of a centred process
  (`sigma_level=3`) and report stack limits at the same sigma level.
- Dimensions vary independently. Correlation, mean shifts and non-linear
  stacks are not modelled yet.

## Planned capabilities

- 3D GD&T-aware analysis on STEP assemblies using small-displacement torsors
- Tolerance allocation optimization
- A mechanism module that predicts robot-arm end-effector error from part tolerances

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

| Version | Target         | Contents                                             |
|---------|----------------|------------------------------------------------------|
| v0.1.0  | January 2027   | 1D statistical engine (worst case, RSS, Monte Carlo) |
| v0.5.0  | Late April 2027 | MVP: 3D GD&T analysis on STEP assemblies            |
| v1.0.0  | August 2027    | Validated release with GUI                           |

See [CHANGELOG.md](CHANGELOG.md) for what changed in each release.

## Validation

Every check is published as a verification record in
[docs/verification/](docs/verification/), with a matching automated test in
`tests/validation/`. v0.1.0 is checked against hand calculations and
closed-form distributions. Textbook benchmarks, NIST test models and
physically measured 3D-printed parts will follow.

## License

[Apache License 2.0](LICENSE)
