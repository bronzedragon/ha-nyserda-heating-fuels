"""Unit-aware price observations shared by all NYSERDA price sources."""
from dataclasses import dataclass
from math import isfinite

# Source unit -> (USD measurement denominator, dollar multiplier).
# Additional source units must be explicitly registered before activation.
SOURCE_UNITS = {
    "cents/gal": ("gal", 0.01),
    "cents/kWh": ("kWh", 0.01),
    "USD/MCF": ("MCF", 1.0),
}


@dataclass(frozen=True)
class PriceObservation:
    source_value: float
    source_unit: str

    def __post_init__(self):
        if self.source_unit not in SOURCE_UNITS:
            raise ValueError(f"Unsupported source unit: {self.source_unit}")
        if not isfinite(self.source_value) or self.source_value <= 0:
            raise ValueError("Price must be finite and positive")

    @property
    def usd_value(self):
        return round(self.source_value * SOURCE_UNITS[self.source_unit][1], 6)

    @property
    def usd_unit(self):
        return "USD/" + SOURCE_UNITS[self.source_unit][0]


def selected_regions(supported, preferred, additional):
    """Select supported regions independently, with statewide fallback."""
    primary = preferred if preferred in supported else "New York Statewide"
    if primary not in supported:
        primary = supported[0] if supported else None
    return list(dict.fromkeys(
        region for region in (primary, *(additional or []))
        if region is not None and region in supported
    ))
