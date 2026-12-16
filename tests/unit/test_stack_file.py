"""Tests for reading stacks from YAML."""

from pathlib import Path

import pytest

from openvariation.io import StackFileError, load_stack, stack_from_dict

EXAMPLE = Path(__file__).parents[2] / "examples" / "axial_gap.yaml"


def minimal(**dim):
    d = {"name": "A", "nominal": 10.0, "tol": 0.1}
    d.update(dim)
    return {"name": "Gap", "dimensions": [d]}


def test_load_example_file():
    s = load_stack(EXAMPLE)
    assert s.name == "Axial gap"
    assert s.lsl == 0.0 and s.usl == 0.30
    assert len(s.dimensions) == 4
    assert s.nominal == pytest.approx(0.20)
    assert s.mean == pytest.approx(0.15)
    assert s.worst_case().lower == pytest.approx(-0.09)
    spacer = s.dimensions[2]
    assert (spacer.upper, spacer.lower, spacer.direction) == (0.10, 0.0, -1)


def test_symmetric_tol_and_default_direction():
    d = stack_from_dict(minimal()).dimensions[0]
    assert (d.upper, d.lower, d.direction) == (0.1, -0.1, 1)


def test_integer_values_accepted():
    d = stack_from_dict(minimal(nominal=10, tol=0)).dimensions[0]
    assert d.nominal == 10.0 and d.half_tol == 0.0


def test_spec_limits_optional():
    s = stack_from_dict(minimal())
    assert s.lsl is None and s.usl is None


@pytest.mark.parametrize(
    "data, message",
    [
        ([1, 2], "mapping"),
        ({"dimensions": []}, "missing 'name'"),
        ({"name": "Gap"}, "missing 'dimensions'"),
        ({"name": "Gap", "dimensions": []}, "non-empty list"),
        ({"name": "Gap", "dimensions": [5]}, "must be a mapping"),
        ({"name": "Gap", "dimensions": [{"name": "A", "nominal": 1}]}, "needs 'tol'"),
        (minimal(tol=-0.1), "must not be negative"),
        (minimal(upper=0.1, lower=-0.1), "not both"),
        ({"name": "Gap", "dimensions": [{"name": "A", "nominal": 1, "upper": 0.1}]},
         "missing 'lower'"),
        (minimal(nominal="ten"), "'nominal' must be a number"),
        (minimal(direction=0), "'direction' must be +1 or -1"),
        (minimal(direction=True), "'direction' must be +1 or -1"),
        (minimal(tolerance=0.1), "unknown field(s) tolerance"),
        ({**minimal(), "spec": 1}, "unknown field(s) spec"),
        ({**minimal(), "lsl": 1.0, "usl": 0.0}, "lsl (1.0) is above usl"),
        ({"name": "Gap", "dimensions": [{"name": "A", "nominal": 1, "upper": -0.1,
                                          "lower": 0.1}]}, "below lower deviation"),
    ],
)
def test_bad_input_raises(data, message):
    with pytest.raises(StackFileError) as info:
        stack_from_dict(data)
    assert message in str(info.value)


def test_file_errors_name_the_file(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("name: Gap\ndimensions: []\n", encoding="utf-8")
    with pytest.raises(StackFileError, match="bad.yaml"):
        load_stack(bad)


def test_invalid_yaml(tmp_path):
    bad = tmp_path / "broken.yaml"
    bad.write_text("name: [unclosed\n", encoding="utf-8")
    with pytest.raises(StackFileError, match="not valid YAML"):
        load_stack(bad)
