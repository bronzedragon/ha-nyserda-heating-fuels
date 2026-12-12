"""Source definitions for active heating fuels; extend with utility adapters."""
from dataclasses import dataclass

from .const import (
    FUEL_PROPANE, FUEL_HEATING_OIL, FUEL_KEROSENE,
    URL_PROPANE, URL_HEATING_OIL, URL_KEROSENE, FUEL_REGIONS,
)


@dataclass(frozen=True)
class PriceSource:
    url: str
    layout: str
    marker: str
    regions: tuple[str, ...]
    native_unit: str = "cents/gal"
    sector: str = "residential"


PRICE_SOURCES = {
    FUEL_PROPANE: PriceSource(
        URL_PROPANE, "regional_summary", "Latest Surveyed Propane Prices",
        tuple(FUEL_REGIONS[FUEL_PROPANE]),
    ),
    FUEL_KEROSENE: PriceSource(
        URL_KEROSENE, "regional_summary", "Latest Surveyed Kerosene Prices",
        tuple(FUEL_REGIONS[FUEL_KEROSENE]),
    ),
    FUEL_HEATING_OIL: PriceSource(
        URL_HEATING_OIL, "seasonal_monthly", "Latest Monthly Average Home Heating Oil Prices",
        tuple(FUEL_REGIONS[FUEL_HEATING_OIL]),
    ),
}
