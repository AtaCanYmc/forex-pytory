import re
from decimal import Decimal, InvalidOperation
from typing import Literal, Optional

from pydantic import BaseModel

_MISSING_TOKENS = {"", "n/a", "na", "--", "-", "tbd", "tba"}
_RANGE_RE = re.compile(
    r"^[-+]?\d+(?:\.\d+)?\s*(?:[-–]|\bto\b)\s*[-+]?\d+(?:\.\d+)?",
    re.IGNORECASE,
)
_VALUE_RE = re.compile(
    r"^(?P<curr>[$€£¥])?\s*(?P<num>[-+]?\d+(?:,\d{3})*(?:\.\d+)?)\s*(?P<suffix>[KMBkmb%])?$"
)


class EconomicValue(BaseModel):
    raw: Optional[str]
    value: Optional[Decimal] = None
    unit: Optional[str] = None
    status: Literal["ok", "missing", "range", "qualitative", "unknown"]


class SurpriseResult(BaseModel):
    absolute: Optional[Decimal] = None
    relative: Optional[Decimal] = None
    directional: Optional[Literal["positive", "negative", "neutral"]] = None
    status: Literal[
        "ok",
        "missing_input",
        "non_numeric",
        "unit_mismatch",
        "zero_forecast",
    ]


def parse_economic_value(raw: Optional[str]) -> EconomicValue:
    """Parse a raw financial string into a Decimal-backed EconomicValue without guessing units."""
    if raw is None:
        return EconomicValue(raw=None, status="missing")
    cleaned = raw.strip().replace("\u2212", "-")
    if cleaned.lower() in _MISSING_TOKENS:
        return EconomicValue(raw=raw, status="missing")
    if _RANGE_RE.match(cleaned):
        return EconomicValue(raw=raw, status="range")

    match = _VALUE_RE.match(cleaned)
    if not match:
        if any(c.isalpha() for c in cleaned):
            return EconomicValue(raw=raw, status="qualitative")
        return EconomicValue(raw=raw, status="unknown")

    num_str = match.group("num").replace(",", "")
    try:
        val = Decimal(num_str)
    except InvalidOperation:
        return EconomicValue(raw=raw, status="unknown")

    curr = match.group("curr")
    suffix = match.group("suffix")
    unit: Optional[str] = None
    if curr and suffix:
        unit = f"{curr}{suffix.upper()}"
    elif curr:
        unit = curr
    elif suffix:
        unit = "%" if suffix == "%" else suffix.upper()

    return EconomicValue(raw=raw, value=val, unit=unit, status="ok")


def compute_surprise(
    actual_raw: Optional[str],
    forecast_raw: Optional[str],
    higher_is_better: Optional[bool] = None,
) -> SurpriseResult:
    """Compute absolute, relative, and optional directional surprise using Decimal."""
    actual = parse_economic_value(actual_raw)
    forecast = parse_economic_value(forecast_raw)

    if actual.status == "missing" or forecast.status == "missing":
        return SurpriseResult(status="missing_input")
    if actual.value is None or forecast.value is None:
        return SurpriseResult(status="non_numeric")
    if actual.unit != forecast.unit:
        return SurpriseResult(status="unit_mismatch")

    absolute = actual.value - forecast.value
    directional: Optional[Literal["positive", "negative", "neutral"]] = None
    if higher_is_better is not None:
        if absolute == 0:
            directional = "neutral"
        elif (absolute > 0 and higher_is_better) or (
            absolute < 0 and not higher_is_better
        ):
            directional = "positive"
        else:
            directional = "negative"

    if forecast.value == 0:
        return SurpriseResult(
            absolute=absolute,
            relative=None,
            directional=directional,
            status="zero_forecast",
        )

    relative = absolute / abs(forecast.value)
    return SurpriseResult(
        absolute=absolute,
        relative=relative,
        directional=directional,
        status="ok",
    )
