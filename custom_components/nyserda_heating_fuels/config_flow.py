from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers import selector

from .const import (
    DOMAIN,
    DEFAULT_SCAN_INTERVAL_HOURS,
    CONF_SCAN_INTERVAL_HOURS,
    CONF_HOME_REGION,
    CONF_ADDITIONAL_REGIONS,
    CONF_FUELS,
    FUEL_CHOICES,
    FUEL_LABELS,
    FUEL_REGIONS,
    FUEL_PROPANE,
)


def normalize_fuels(fuels):
    fuels = [f for f in (fuels or []) if f in FUEL_CHOICES]
    return fuels or [FUEL_PROPANE]


def valid_regions_for_fuels(fuels):
    fuels = normalize_fuels(fuels)
    region_sets = [set(FUEL_REGIONS[f]) for f in fuels]
    available = set.union(*region_sets)
    ordered = ["New York Statewide"] + sorted(r for r in available if r != "New York Statewide")
    return ordered or ["New York Statewide"]


def fuel_selector(default):
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[
                selector.SelectOptionDict(value=k, label=FUEL_LABELS[k])
                for k in FUEL_CHOICES
            ],
            multiple=True,
        )
    )


def region_selector(options, multiple=False):
    return selector.SelectSelector(
        selector.SelectSelectorConfig(
            options=[selector.SelectOptionDict(value=r, label=r) for r in options],
            multiple=multiple,
        )
    )


class NyserdaHeatingFuelsConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self):
        self._fuels = [FUEL_PROPANE]
        self._scan_hours = DEFAULT_SCAN_INTERVAL_HOURS

    async def async_step_user(self, user_input=None):
        if user_input is not None:
            self._scan_hours = user_input.get(CONF_SCAN_INTERVAL_HOURS, DEFAULT_SCAN_INTERVAL_HOURS)
            self._fuels = normalize_fuels(user_input.get(CONF_FUELS))
            return await self.async_step_region()

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_SCAN_INTERVAL_HOURS, default=DEFAULT_SCAN_INTERVAL_HOURS): vol.All(vol.Coerce(int), vol.Range(min=1, max=168)),
                    vol.Required(CONF_FUELS, default=self._fuels): fuel_selector(self._fuels),
                }
            ),
        )

    async def async_step_region(self, user_input=None):
        valid = valid_regions_for_fuels(self._fuels)

        if user_input is not None:
            home_region = user_input.get(CONF_HOME_REGION, "New York Statewide")
            if home_region not in valid:
                home_region = "New York Statewide"

            return self.async_create_entry(
                title="NYSERDA Energy Prices",
                data={
                    CONF_SCAN_INTERVAL_HOURS: self._scan_hours,
                    CONF_FUELS: self._fuels,
                    CONF_HOME_REGION: home_region,
                },
            )

        return self.async_show_form(
            step_id="region",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_HOME_REGION, default="New York Statewide"): region_selector(valid),
                }
            ),
        )

    @staticmethod
    def async_get_options_flow(config_entry):
        return NyserdaHeatingFuelsOptionsFlow(config_entry)


class NyserdaHeatingFuelsOptionsFlow(config_entries.OptionsFlow):
    def __init__(self, config_entry):
        self._fuels = normalize_fuels(config_entry.options.get(CONF_FUELS) or config_entry.data.get(CONF_FUELS))
        self._home_region = config_entry.options.get(CONF_HOME_REGION) or config_entry.data.get(CONF_HOME_REGION) or "New York Statewide"

    async def async_step_init(self, user_input=None):
        if user_input is not None:
            self._fuels = normalize_fuels(user_input.get(CONF_FUELS))
            return await self.async_step_regions()

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_FUELS, default=self._fuels): fuel_selector(self._fuels),
                }
            ),
        )

    async def async_step_regions(self, user_input=None):
        valid = valid_regions_for_fuels(self._fuels)

        if self._home_region not in valid:
            self._home_region = "New York Statewide"

        additional_default = self.config_entry.options.get(CONF_ADDITIONAL_REGIONS, [])
        additional_default = [r for r in additional_default if r in valid and r != self._home_region]

        if user_input is not None:
            home_region = user_input.get(CONF_HOME_REGION, "New York Statewide")
            if home_region not in valid:
                home_region = "New York Statewide"
            additional = user_input.get(CONF_ADDITIONAL_REGIONS, [])
            additional = [r for r in additional if r in valid and r != home_region]

            return self.async_create_entry(
                title="",
                data={
                    CONF_FUELS: self._fuels,
                    CONF_HOME_REGION: home_region,
                    CONF_ADDITIONAL_REGIONS: additional,
                },
            )

        return self.async_show_form(
            step_id="regions",
            data_schema=vol.Schema(
                {
                    vol.Optional(CONF_HOME_REGION, default=self._home_region): region_selector(valid),
                    vol.Optional(CONF_ADDITIONAL_REGIONS, default=additional_default): region_selector(valid, multiple=True),
                }
            ),
        )
