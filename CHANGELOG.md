# Changelog

All notable changes to OpenVariation are recorded here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and the project uses
[semantic versioning](https://semver.org/). Before v1.0 the API may change in
any minor release.

## [0.1.0] - 2026-12-16

First release: a 1D statistical tolerance stack-up engine.

### Added

- `Dimension`: a toleranced dimension with signed upper and lower deviations
  and a direction (+1 or -1) in the stack.
- `Stack`: a chain of dimensions with optional lower and upper spec limits.
  - `worst_case()`: arithmetic worst-case limits.
  - `rss()`: root-sum-square limits, Cp, Cpk and predicted fraction out of spec.
  - `monte_carlo()`: simulation with normal, uniform or triangular part
    distributions and a reproducible seed.
  - `contributions()`: each dimension's share of the worst-case range and of
    the RSS variance.
  - `summary()`: plain-text report of all of the above.
- YAML stack files (`openvariation.io.load_stack`), with clear errors for
  missing or invalid fields.
- Command-line interface: `openvariation analyze <file.yaml>` (also
  `python -m openvariation`).
- Example stack: `examples/axial_gap.yaml`.
- Verification records VR-001 to VR-004 in `docs/verification/`, each with a
  matching automated test in `tests/validation/`.

[0.1.0]: https://github.com/DoniVe174/openvariation/releases/tag/v0.1.0
