"""Model of a single toleranced dimension in a 1D stack-up."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Dimension:
    """One toleranced dimension in a 1D tolerance stack.

    Parameters
    ----------
    name : str
        Label used in reports, e.g. "Housing internal length".
    nominal : float
        Drawing size in mm.
    upper : float
        Signed upper deviation in mm, e.g. +0.10.
    lower : float
        Signed lower deviation in mm, e.g. -0.05.
    direction : int
        +1 if making this dimension bigger makes the result bigger,
        -1 if it makes the result smaller.
    """

    name: str
    nominal: float
    upper: float
    lower: float
    direction: int = 1

    def __post_init__(self) -> None:
        """Check the inputs as soon as a Dimension is created."""
        if self.upper < self.lower:
            raise ValueError(
                f"{self.name}: upper deviation ({self.upper}) "
                f"is below lower deviation ({self.lower})"
            )
        if self.direction not in (1, -1):
            raise ValueError(
                f"{self.name}: direction must be +1 or -1, got {self.direction}"
            )

    @property
    def mean(self) -> float:
        """Centre of the tolerance zone (mm)."""
        return self.nominal + (self.upper + self.lower) / 2

    @property
    def half_tol(self) -> float:
        """Half the width of the tolerance zone (mm)."""
        return (self.upper - self.lower) / 2