"""Read a 1D tolerance stack from a YAML file.

File format
-----------
.. code-block:: yaml

    name: Axial gap
    lsl: 0.00          # optional lower spec limit of the result (mm)
    usl: 0.30          # optional upper spec limit of the result (mm)
    dimensions:
      - name: Housing
        nominal: 50.00
        tol: 0.10        # symmetric: +/-0.10
        direction: +1
      - name: Spacer
        nominal: 10.00
        upper: 0.10      # asymmetric: +0.10 / -0.00
        lower: 0.00
        direction: -1

Each dimension gives either ``tol`` (a symmetric +/- tolerance) or both
``upper`` and ``lower`` (signed deviations). ``direction`` defaults to +1.
"""

from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from openvariation.analysis.stackup import Stack
from openvariation.model.dimension import Dimension

_STACK_KEYS = {"name", "lsl", "usl", "dimensions"}
_DIM_KEYS = {"name", "nominal", "tol", "upper", "lower", "direction"}


class StackFileError(ValueError):
    """A stack file is missing a field or has a field with a bad value."""


def load_stack(path: str | Path) -> Stack:
    """Read a :class:`~openvariation.analysis.stackup.Stack` from a YAML file."""
    path = Path(path)
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except yaml.YAMLError as exc:
        raise StackFileError(f"{path}: not valid YAML: {exc}") from exc
    try:
        return stack_from_dict(data)
    except StackFileError as exc:
        raise StackFileError(f"{path}: {exc}") from exc


def stack_from_dict(data: Any) -> Stack:
    """Build a Stack from parsed YAML (a dict in the file format above)."""
    if not isinstance(data, Mapping):
        raise StackFileError("the file must contain a mapping with 'name' and 'dimensions'")
    _reject_unknown(data, _STACK_KEYS, "stack")
    name = _require(data, "name", "stack")
    if not isinstance(name, str):
        raise StackFileError(f"stack 'name' must be text, got {name!r}")
    raw_dims = _require(data, "dimensions", name)
    if not isinstance(raw_dims, list) or not raw_dims:
        raise StackFileError(f"{name}: 'dimensions' must be a non-empty list")
    dims = [_dimension(item, i) for i, item in enumerate(raw_dims, start=1)]
    try:
        return Stack(
            name,
            dims,
            lsl=_number(data.get("lsl"), "lsl", name, optional=True),
            usl=_number(data.get("usl"), "usl", name, optional=True),
        )
    except ValueError as exc:
        raise StackFileError(str(exc)) from exc


def _dimension(item: Any, index: int) -> Dimension:
    where = f"dimension {index}"
    if not isinstance(item, Mapping):
        raise StackFileError(f"{where}: must be a mapping, got {item!r}")
    if "name" in item:
        where = f"dimension {index} ({item['name']})"
    _reject_unknown(item, _DIM_KEYS, where)
    name = str(_require(item, "name", where))
    nominal = _number(_require(item, "nominal", where), "nominal", where)

    has_tol = "tol" in item
    has_dev = "upper" in item or "lower" in item
    if has_tol and has_dev:
        raise StackFileError(f"{where}: give either 'tol' or 'upper'/'lower', not both")
    if has_tol:
        tol = _number(item["tol"], "tol", where)
        if tol < 0:
            raise StackFileError(f"{where}: 'tol' must not be negative, got {tol}")
        upper, lower = tol, -tol
    elif has_dev:
        upper = _number(_require(item, "upper", where), "upper", where)
        lower = _number(_require(item, "lower", where), "lower", where)
    else:
        raise StackFileError(f"{where}: needs 'tol' or both 'upper' and 'lower'")

    direction = item.get("direction", 1)
    if isinstance(direction, bool) or direction not in (1, -1):
        raise StackFileError(f"{where}: 'direction' must be +1 or -1, got {direction!r}")
    try:
        return Dimension(name, nominal, upper=upper, lower=lower, direction=int(direction))
    except ValueError as exc:
        raise StackFileError(str(exc)) from exc


def _require(data: Mapping, key: str, where: str) -> Any:
    if key not in data or data[key] is None:
        raise StackFileError(f"{where}: missing '{key}'")
    return data[key]


def _number(value: Any, key: str, where: str, optional: bool = False) -> float | None:
    if value is None and optional:
        return None
    if isinstance(value, bool) or not isinstance(value, int | float):
        raise StackFileError(f"{where}: '{key}' must be a number, got {value!r}")
    return float(value)


def _reject_unknown(data: Mapping, allowed: set[str], where: str) -> None:
    unknown = sorted(str(k) for k in data if k not in allowed)
    if unknown:
        raise StackFileError(
            f"{where}: unknown field(s) {', '.join(unknown)}; "
            f"allowed: {', '.join(sorted(allowed))}"
        )
