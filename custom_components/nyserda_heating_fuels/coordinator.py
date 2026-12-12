from __future__ import annotations

import asyncio
import logging
from dataclasses import dataclass
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN, DEFAULT_SCAN_INTERVAL_HOURS, CONF_FUELS, FUEL_CHOICES, FUEL_PROPANE
from .price_parser import parse_prices
from .price_model import PriceObservation
from .sources import PRICE_SOURCES

_LOGGER = logging.getLogger(__name__)


@dataclass
class NyserdaHeatingFuelsData:
    observations: dict[str, dict[str, PriceObservation]]
    last_updated: dict[str, str | None]
    sources: dict[str, str]
    errors: dict[str, str]


class NyserdaHeatingFuelsCoordinator(DataUpdateCoordinator[NyserdaHeatingFuelsData]):
    def __init__(self, hass: HomeAssistant, scan_interval_hours: int = DEFAULT_SCAN_INTERVAL_HOURS, entry: ConfigEntry | None = None):
        self._entry = entry
        super().__init__(
            hass, logger=_LOGGER, name=DOMAIN,
            update_interval=timedelta(hours=max(1, scan_interval_hours)),
        )

    def _selected_fuels(self) -> list[str]:
        fuels = None
        if self._entry is not None:
            fuels = self._entry.options.get(CONF_FUELS)
            if fuels is None:
                fuels = self._entry.data.get(CONF_FUELS, [])
        return list(dict.fromkeys(f for f in (fuels or []) if f in FUEL_CHOICES)) or [FUEL_PROPANE]

    async def _fetch_html(self, url: str) -> str:
        session = async_get_clientsession(self.hass)
        headers = {
            "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HomeAssistant/nyserda_heating_fuels Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Referer": "https://www.nyserda.ny.gov/Energy-Prices",
        }
        async with asyncio.timeout(25):
            async with session.get(url, headers=headers) as response:
                response.raise_for_status()
                return await response.text()

    async def _async_update_data(self) -> NyserdaHeatingFuelsData:
        prices_all = {}
        updated_all = {}
        sources = {}
        errors = {}

        for fuel in self._selected_fuels():
            source = PRICE_SOURCES[fuel]
            try:
                html = await self._fetch_html(source.url)
                prices, updated = await self.hass.async_add_executor_job(parse_prices, html, source)
                prices_all[fuel] = {
                    region: PriceObservation(value, source.native_unit)
                    for region, value in prices.items()
                }
                updated_all[fuel] = updated
                sources[fuel] = source.url
            except Exception as err:
                errors[fuel] = str(err)
                _LOGGER.warning("Unable to update %s prices: %s", fuel, err)

        if not prices_all:
            raise UpdateFailed(f"No selected NYSERDA price sources returned valid prices: {errors}")

        return NyserdaHeatingFuelsData(prices_all, updated_all, sources, errors)
