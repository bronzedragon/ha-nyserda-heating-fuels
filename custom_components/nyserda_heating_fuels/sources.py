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


# Cataloged for the next milestone; not polled or selectable yet.
UTILITY_PRICE_SOURCES = {
    **{
        f"electricity_{sector.lower()}": PriceSource(
            f"https://www.nyserda.ny.gov/Energy-Prices/Electricity/Monthly-Avg-Electricity-{sector}",
            "calendar_monthly", "New York - Statewide", ("New York Statewide",),
            native_unit="cents/kWh", sector=sector.lower(),
        )
        for sector in ("Residential", "Commercial", "Industrial")
    },
    **{
        f"natural_gas_{sector.lower()}": PriceSource(
            f"https://www.nyserda.ny.gov/Energy-Prices/Natural-Gas/Monthly-Average-Price-of-Natural-Gas-{sector}",
            "calendar_monthly", "New York - Statewide", ("New York Statewide",),
            native_unit="USD/MCF", sector=sector.lower(),
        )
        for sector in ("Residential", "Commercial", "Industrial")
    },
}
