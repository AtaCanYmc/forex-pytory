from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field


class IndicatorMetadata(BaseModel):
    id: str
    name: str
    country: Optional[str] = None
    currency: Optional[str] = None
    category: str
    frequency: str
    unit: Optional[str] = None
    interpretation: Literal["higher_positive", "lower_positive", "unknown"] = "unknown"
    aliases: List[str] = Field(default_factory=list)
    source_aliases: Dict[str, List[str]] = Field(default_factory=dict)
    seasonal_adjustment: Optional[str] = None


class IndicatorResolution(BaseModel):
    status: Literal["resolved", "unresolved", "ambiguous"]
    indicator_id: Optional[str] = None
    metadata: Optional[IndicatorMetadata] = None
    matched_alias: Optional[str] = None
    candidates: List[str] = Field(default_factory=list)


_DEFAULT_INDICATORS = [
    IndicatorMetadata(
        id="CPI_MOM",
        name="Consumer Price Index m/m",
        category="inflation",
        frequency="monthly",
        unit="%",
        interpretation="unknown",
        aliases=["CPI m/m"],
    ),
    IndicatorMetadata(
        id="CPI_YOY",
        name="Consumer Price Index y/y",
        category="inflation",
        frequency="monthly",
        unit="%",
        interpretation="unknown",
        aliases=["CPI y/y"],
    ),
    IndicatorMetadata(
        id="CORE_CPI_MOM",
        name="Core Consumer Price Index m/m",
        category="inflation",
        frequency="monthly",
        unit="%",
        interpretation="unknown",
        aliases=["Core CPI m/m"],
    ),
    IndicatorMetadata(
        id="PPI_MOM",
        name="Producer Price Index m/m",
        category="inflation",
        frequency="monthly",
        unit="%",
        interpretation="unknown",
        aliases=["PPI m/m"],
    ),
    IndicatorMetadata(
        id="CORE_PPI_MOM",
        name="Core Producer Price Index m/m",
        category="inflation",
        frequency="monthly",
        unit="%",
        interpretation="unknown",
        aliases=["Core PPI m/m"],
    ),
    IndicatorMetadata(
        id="GDP_QOQ",
        name="Gross Domestic Product q/q",
        category="growth",
        frequency="quarterly",
        unit="%",
        interpretation="higher_positive",
        aliases=["GDP q/q", "Advance GDP q/q", "Prelim GDP q/q", "Final GDP q/q"],
    ),
    IndicatorMetadata(
        id="NFP",
        name="Nonfarm Payrolls",
        country="US",
        currency="USD",
        category="employment",
        frequency="monthly",
        unit="K",
        interpretation="higher_positive",
        aliases=["Non-Farm Employment Change", "Nonfarm Payrolls"],
    ),
    IndicatorMetadata(
        id="UNEMPLOYMENT_RATE",
        name="Unemployment Rate",
        category="employment",
        frequency="monthly",
        unit="%",
        interpretation="lower_positive",
        aliases=["Unemployment Rate"],
    ),
    IndicatorMetadata(
        id="INTEREST_RATE",
        name="Central Bank Interest Rate Decision",
        category="monetary_policy",
        frequency="scheduled",
        unit="%",
        interpretation="unknown",
        aliases=["Federal Funds Rate", "Main Refinancing Rate", "Official Bank Rate"],
    ),
    IndicatorMetadata(
        id="RETAIL_SALES_MOM",
        name="Retail Sales m/m",
        category="consumption",
        frequency="monthly",
        unit="%",
        interpretation="higher_positive",
        aliases=["Retail Sales m/m"],
    ),
    IndicatorMetadata(
        id="CORE_RETAIL_SALES_MOM",
        name="Core Retail Sales m/m",
        category="consumption",
        frequency="monthly",
        unit="%",
        interpretation="higher_positive",
        aliases=["Core Retail Sales m/m"],
    ),
    IndicatorMetadata(
        id="ISM_MANUFACTURING_PMI",
        name="ISM Manufacturing PMI",
        country="US",
        currency="USD",
        category="business_activity",
        frequency="monthly",
        unit=None,
        interpretation="higher_positive",
        aliases=["ISM Manufacturing PMI"],
    ),
    IndicatorMetadata(
        id="FLASH_MANUFACTURING_PMI",
        name="Flash Manufacturing PMI",
        category="business_activity",
        frequency="monthly",
        unit=None,
        interpretation="higher_positive",
        aliases=["Flash Manufacturing PMI"],
    ),
    IndicatorMetadata(
        id="SERVICES_PMI",
        name="Services PMI",
        category="business_activity",
        frequency="monthly",
        unit=None,
        interpretation="higher_positive",
        aliases=["Services PMI"],
    ),
    IndicatorMetadata(
        id="INITIAL_JOBLESS_CLAIMS",
        name="Initial Jobless Claims",
        country="US",
        currency="USD",
        category="employment",
        frequency="weekly",
        unit="K",
        interpretation="lower_positive",
        aliases=["Unemployment Claims", "Initial Jobless Claims"],
    ),
]


class IndicatorRegistry:
    """Deterministic registry mapping provider event names to canonical indicators."""

    def __init__(self, indicators: Optional[List[IndicatorMetadata]] = None) -> None:
        self._indicators: Dict[str, IndicatorMetadata] = {}
        for ind in indicators if indicators is not None else _DEFAULT_INDICATORS:
            self.register(ind)

    def register(self, indicator: IndicatorMetadata) -> None:
        self._indicators[indicator.id] = indicator

    def get(self, indicator_id: str) -> Optional[IndicatorMetadata]:
        return self._indicators.get(indicator_id)

    def resolve(
        self,
        event_name: str,
        currency: Optional[str] = None,
        source: Optional[str] = None,
    ) -> IndicatorResolution:
        """Resolve a provider event name using exact case-insensitive alias matching."""
        target = event_name.strip().lower()
        if not target:
            return IndicatorResolution(status="unresolved")

        curr_norm = currency.strip().upper() if currency else None
        src_norm = source.strip().lower() if source else None
        matches: List[tuple[IndicatorMetadata, str]] = []

        for ind in self._indicators.values():
            if ind.currency and curr_norm and ind.currency.upper() != curr_norm:
                continue
            pool = list(ind.aliases)
            if src_norm and src_norm in ind.source_aliases:
                pool = ind.source_aliases[src_norm] + pool
            for alias in pool:
                if alias.strip().lower() == target:
                    matches.append((ind, alias))
                    break

        if not matches:
            return IndicatorResolution(status="unresolved")
        if len(matches) > 1:
            return IndicatorResolution(
                status="ambiguous",
                candidates=[m[0].id for m in matches],
            )
        ind, matched_alias = matches[0]
        return IndicatorResolution(
            status="resolved",
            indicator_id=ind.id,
            metadata=ind,
            matched_alias=matched_alias,
        )
