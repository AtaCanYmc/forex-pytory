import re
from decimal import Decimal, InvalidOperation
from typing import Iterable, Literal, Optional, Tuple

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


_SCALE_FACTORS = {
    "K": Decimal("1000"),
    "M": Decimal("1000000"),
    "B": Decimal("1000000000"),
}


def _normalize_scale(ev: EconomicValue) -> Tuple[Optional[Decimal], Optional[str]]:
    if ev.value is None:
        return None, ev.unit
    if ev.unit and ev.unit[-1] in _SCALE_FACTORS:
        factor = _SCALE_FACTORS[ev.unit[-1]]
        base_unit = ev.unit[:-1] or None
        return ev.value * factor, base_unit
    return ev.value, ev.unit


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

    act_val, act_unit = _normalize_scale(actual)
    fcst_val, fcst_unit = _normalize_scale(forecast)
    if act_unit != fcst_unit or act_val is None or fcst_val is None:
        return SurpriseResult(status="unit_mismatch")

    absolute = act_val - fcst_val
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

    if fcst_val == 0:
        return SurpriseResult(
            absolute=absolute,
            relative=None,
            directional=directional,
            status="zero_forecast",
        )

    relative = absolute / abs(fcst_val)
    return SurpriseResult(
        absolute=absolute,
        relative=relative,
        directional=directional,
        status="ok",
    )


class SurpriseStats(BaseModel):
    surprise: SurpriseResult
    mean: Optional[Decimal] = None
    std_dev: Optional[Decimal] = None
    z_score: Optional[Decimal] = None
    percentile: Optional[Decimal] = None
    sample_count: int = 0
    missing_count: int = 0
    status: Literal[
        "ok",
        "insufficient_samples",
        "zero_variance",
        "current_invalid",
    ]


def compute_historical_surprise_stats(
    actual_raw: Optional[str],
    forecast_raw: Optional[str],
    historical_pairs: Iterable[Tuple[Optional[str], Optional[str]]],
    higher_is_better: Optional[bool] = None,
) -> SurpriseStats:
    """Compute historical mean, std_dev, z-score, and percentile over valid surprises."""
    current = compute_surprise(
        actual_raw, forecast_raw, higher_is_better=higher_is_better
    )
    valid_vals: list[Decimal] = []
    missing_count = 0

    for h_act, h_fcst in historical_pairs:
        res = compute_surprise(h_act, h_fcst, higher_is_better=higher_is_better)
        if res.absolute is not None:
            valid_vals.append(res.absolute)
        else:
            missing_count += 1

    n = len(valid_vals)
    if current.absolute is None:
        return SurpriseStats(
            surprise=current,
            sample_count=n,
            missing_count=missing_count,
            status="current_invalid",
        )
    if n < 2:
        return SurpriseStats(
            surprise=current,
            sample_count=n,
            missing_count=missing_count,
            status="insufficient_samples",
        )

    mean = sum(valid_vals, Decimal("0")) / Decimal(n)
    variance = sum(((x - mean) ** 2 for x in valid_vals), Decimal("0")) / Decimal(n - 1)
    std_dev = variance.sqrt()
    below_or_eq = sum(1 for x in valid_vals if x <= current.absolute)
    percentile = (Decimal(below_or_eq) / Decimal(n)) * Decimal("100")

    if std_dev == 0:
        return SurpriseStats(
            surprise=current,
            mean=mean,
            std_dev=Decimal("0"),
            z_score=None,
            percentile=percentile,
            sample_count=n,
            missing_count=missing_count,
            status="zero_variance",
        )

    z_score = (current.absolute - mean) / std_dev
    return SurpriseStats(
        surprise=current,
        mean=mean,
        std_dev=std_dev,
        z_score=z_score,
        percentile=percentile,
        sample_count=n,
        missing_count=missing_count,
        status="ok",
    )
