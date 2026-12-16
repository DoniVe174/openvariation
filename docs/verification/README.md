# Verification records

Each record documents one check of OpenVariation against an independent
reference. Every record has an automated test, so the check runs again in CI on
every change.

| ID | What is checked | Reference | Test | Status |
|----|-----------------|-----------|------|--------|
| [VR-001](VR-001.md) | Worst case, RSS, Cp and fraction out on a 4-part stack | Hand calculation | `test_vr001_*` | Pass |
| [VR-002](VR-002.md) | Monte Carlo with uniform parts | Irwin–Hall distribution (exact) | `test_vr002_*` | Pass |
| [VR-003](VR-003.md) | Monte Carlo with triangular parts, and two uniform parts summing to a triangle | Triangular distribution (exact) | `test_vr003_*` | Pass |
| [VR-004](VR-004.md) | Normal tail fraction from RSS and from Monte Carlo | Standard normal distribution (exact) | `test_vr004_*` | Pass |

All tests are in `tests/validation/test_analytical.py`.

## Acceptance rules

- **Deterministic methods** (worst case, RSS): must match the reference to
  floating-point precision (`pytest.approx` defaults, relative 1e-6).
- **Monte Carlo fractions**: the sampled fraction out of spec must be within
  5 binomial standard errors, `5·√(p(1−p)/n)`, of the exact value, with
  n = 400 000 and a fixed seed. Standard deviations must be within 1 %.

## Writing a new record

Copy an existing record and fill in: purpose, setup (every input value),
reference (the source, or the derivation if it is closed-form), acceptance
rule, result, and the test that runs it. Add a row to the table above.

## Planned

- Published textbook stack-up problems (with full citation and page number)
- NIST test models (3D, from v0.5.0)
- Physically measured 3D-printed assemblies
