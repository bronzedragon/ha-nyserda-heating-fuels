from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import timedelta

import async_timeout

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    DOMAIN,
    DEFAULT_SCAN_INTERVAL_HOURS,
    CONF_FUELS,
    FUEL_CHOICES,
    FUEL_REGIONS,
    URL_PROPANE,
    URL_HEATING_OIL,
    URL_KEROSENE,
    FUEL_PROPANE,
    FUEL_HEATING_OIL,
    FUEL_KEROSENE,
)

_LAST_UPDATED_RE = re.compile(r"Last updated:\s*([0-9]{1,2}/[0-9]{1,2}/[0-9]{4})", re.IGNORECASE)


def _strip_tags(html: str) -> str:
    html = re.sub(r"(?is)<script.*?>.*?</script>", " ", html)
    html = re.sub(r"(?is)<style.*?>.*?</style>", " ", html)
    html = re.sub(r"(?s)<[^>]+>", " ", html)
    html = re.sub(r"[ \t\r\f\v]+", " ", html)
    return html


def _parse_last_updated(text: str) -> str | None:
    m = _LAST_UPDATED_RE.search(text)
    return m.group(1) if m else None


def _parse_latest_table(text: str, section_marker: str, regions: list[str]) -> dict[str, float]:
    idx = text.lower().find(section_marker.lower())
    if idx == -1:
        raise ValueError(f"Could not find section marker: {section_marker!r}")
    section = text[idx : idx + 4000]

    prices: dict[str, float] = {}
    for region in regions:
        m = re.search(rf"{re.escape(region)}\s+([0-9]+(?:\.[0-9]+)?)", section)
        if m:
            prices[region] = float(m.group(1))
    if not prices:
        raise ValueError(f"Parsed zero prices for marker {section_marker!r}")
    return prices


@dataclass
class NyserdaHeatingFuelsData:
    prices_cents: dict[str, dict[str, float]]
    last_updated: dict[str, str | None]
    sources: dict[str, str]


class NyserdaHeatingFuelsCoordinator(DataUpdateCoordinator[NyserdaHeatingFuelsData]):
    def __init__(self, hass: HomeAssistant, scan_interval_hours: int = DEFAULT_SCAN_INTERVAL_HOURS, entry: ConfigEntry | None = None):
        self._entry = entry
        super().__init__(
            hass,
            logger=__import__("logging").getLogger(__name__),
            name=DOMAIN,
            update_interval=timedelta(hours=scan_interval_hours),
        )

    def _selected_fuels(self) -> list[str]:
        fuels = None
        if self._entry is not None:
            fuels = self._entry.options.get(CONF_FUELS)
            if fuels is None:
                fuels = self._entry.data.get(CONF_FUELS, [])
        fuels = [f for f in (fuels or []) if f in FUEL_CHOICES]
        return fuels or [FUEL_PROPANE]

    async def _fetch_text(self, url: str) -> str:
        """Fetch NYSERDA HTML pages with browser-like headers to avoid 403 blocks."""
        session = async_get_clientsession(self.hass)
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HomeAssistant/nyserda_heating_fuels Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
            "Referer": "https://www.nyserda.ny.gov/Energy-Prices",
        }
        async with async_timeout.timeout(25):
            resp = await session.get(url, headers=headers)
            resp.raise_for_status()
            html = await resp.text()
        return _strip_tags(html)

    async def _async_update_data(self) -> NyserdaHeatingFuelsData:
        fuels = self._selected_fuels()

        sources = {
            FUEL_PROPANE: URL_PROPANE,
            FUEL_HEATING_OIL: URL_HEATING_OIL,
            FUEL_KEROSENE: URL_KEROSENE,
        }

        prices_all: dict[str, dict[str, float]] = {}
        updated_all: dict[str, str | None] = {}

        try:
            for fuel in fuels:
                url = sources[fuel]
                text = await self._fetch_text(url)
                updated_all[fuel] = _parse_last_updated(text)

                if fuel == FUEL_HEATING_OIL:
                    prices_all[fuel] = _parse_latest_table(
                        text,
                        "Latest Monthly Average Home Heating Oil Prices",
                        FUEL_REGIONS[fuel],
                    )
                elif fuel == FUEL_PROPANE:
                    prices_all[fuel] = _parse_latest_table(
                        text,
                        "Latest Surveyed Propane Prices",
                        FUEL_REGIONS[fuel],
                    )
                elif fuel == FUEL_KEROSENE:
                    prices_all[fuel] = _parse_latest_table(
                        text,
                        "Latest Surveyed Kerosene Prices",
                        FUEL_REGIONS[fuel],
                    )
                else:
                    raise ValueError(f"Unknown fuel: {fuel}")
        except Exception as err:
            raise UpdateFailed(f"Error updating NYSERDA heating fuels: {err}") from err

        return NyserdaHeatingFuelsData(
            prices_cents=prices_all,
            last_updated=updated_all,
            sources={f: sources[f] for f in fuels},
        )
