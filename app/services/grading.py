"""Grading rules for Mexican secondary schools (SEP, 5-10 scale).

* Term grades are integers or one-decimal values between 5 and 10.
* The final grade is the average of the three terms, truncated (not rounded)
  to one decimal, which is how official report cards are computed.
* A final grade below 6.0 is failing.
"""

from decimal import ROUND_DOWN, Decimal
from statistics import fmean

MIN_GRADE, MAX_GRADE, PASSING = 5.0, 10.0, 6.0


def validate_grade(value: float) -> float:
    if not MIN_GRADE <= value <= MAX_GRADE:
        raise ValueError(f"Grade must be between {MIN_GRADE} and {MAX_GRADE}")
    if Decimal(str(value)).as_tuple().exponent < -1:
        raise ValueError("Grades accept at most one decimal")
    return value


def truncate_1(value: float) -> float:
    return float(Decimal(str(value)).quantize(Decimal("0.1"), rounding=ROUND_DOWN))


def final_grade(term_grades: list[float]) -> float | None:
    """Average of available terms, truncated to one decimal. ``None`` if empty."""
    if not term_grades:
        return None
    return truncate_1(fmean(term_grades))


def is_failing(final: float | None) -> bool:
    return final is not None and final < PASSING
