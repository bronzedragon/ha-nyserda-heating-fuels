from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import (
    DOMAIN, CONF_FUELS, CONF_HOME_REGION, CONF_ADDITIONAL_REGIONS,
    FUEL_PROPANE, FUEL_HEATING_OIL, FUEL_KEROSENE, FUEL_CHOICES,
    FUEL_LABELS, FUEL_REGIONS, REGION_SLUGS,
)
from .coordinator import NyserdaHeatingFuelsCoordinator
from .price_model import selected_regions

PROPANE_VAPOR_FT3_PER_GAL = 35.97
KWH_PER_GAL_HEATING_OIL = 40.7
KWH_PER_GAL_KEROSENE = 39.56


def _cents_to_usd(cents):
    return round(cents / 100, 6)


def _usd_per_gal_to_usd_per_ft3(usd_per_gal):
    return round(usd_per_gal / PROPANE_VAPOR_FT3_PER_GAL, 6)


def _usd_per_gal_to_usd_per_kwh(usd_per_gal, kwh_per_gal):
    return round(usd_per_gal / kwh_per_gal, 6)


def _region_slug(region):
    return REGION_SLUGS.get(region, region.lower().replace(" ", "_"))


def _price_identity(entry_id, fuel, region, unit, system_currency="USD"):
    """Return a unit-qualified name, suggested object ID and stable unique ID."""
    suffix = {"gal": "gal", "ft³": "ft3", "kWh": "kwh"}[unit]
    key = f"{fuel}_{_region_slug(region)}_price_{suffix}"
    # NYSERDA prices are USD; never imply an unperformed FX conversion.
    symbol = "$" if system_currency == "USD" else "US$"
    return f"{FUEL_LABELS[fuel]} {symbol}/{unit} ({region})", f"nyserda_{key}", f"{entry_id}_{key}"


def _dedupe_keep_order(values):
    return list(dict.fromkeys(values))


def _selected_fuels(entry):
    fuels = entry.options.get(CONF_FUELS, entry.data.get(CONF_FUELS, []))
    return [f for f in fuels if f in FUEL_CHOICES] or [FUEL_PROPANE]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback):
    coordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    home = entry.options.get(CONF_HOME_REGION, entry.data.get(CONF_HOME_REGION, "New York Statewide"))
    additional = entry.options.get(CONF_ADDITIONAL_REGIONS, [])
    currency = "USD"
    system_currency = hass.config.currency or "USD"
    entities = []
    for fuel in _selected_fuels(entry):
        valid = FUEL_REGIONS[fuel]
        regions = selected_regions(valid, home, additional)
        for region in regions:
            args = (coordinator, entry, fuel, region, currency, system_currency)
            entities.append(NyserdaFuelPricePerGallon(*args))
            if fuel == FUEL_PROPANE:
                entities.append(NyserdaFuelPricePerFt3(*args))
            elif fuel in (FUEL_HEATING_OIL, FUEL_KEROSENE):
                entities.append(NyserdaFuelPricePerKWh(*args))
    async_add_entities(entities)


class _BaseNyserdaFuelPrice(CoordinatorEntity[NyserdaHeatingFuelsCoordinator], SensorEntity):
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_has_entity_name = True

    def __init__(self, coordinator, entry, fuel, region, currency, system_currency, *, unit):
        super().__init__(coordinator)
        self._fuel = fuel
        self._region = region
        self._currency = currency
        (
            self._attr_name,
            self._attr_suggested_object_id,
            self._attr_unique_id,
        ) = _price_identity(entry.entry_id, fuel, region, unit, system_currency)
        self._attr_native_unit_of_measurement = f"{currency}/{unit}"

    @property
    def available(self):
        return super().available and self._cents() is not None

    def _observation(self):
        return self.coordinator.data.observations.get(self._fuel, {}).get(self._region)

    def _cents(self):
        observation = self._observation()
        return observation.source_value if observation and observation.source_unit == "cents/gal" else None

    def _usd_per_gallon(self):
        observation = self._observation()
        return observation.usd_value if observation and observation.usd_unit == "USD/gal" else None

    def _common_attrs(self):
        return {
            "fuel": self._fuel,
            "region": self._region,
            "price_cents_per_gallon": self._cents(),
            "source_unit": self._observation().source_unit if self._observation() else None,
            "source_value": self._observation().source_value if self._observation() else None,
            "last_updated": self.coordinator.data.last_updated.get(self._fuel),
            "source": self.coordinator.data.sources.get(self._fuel),
            "source_error": self.coordinator.data.errors.get(self._fuel),
        }


class NyserdaFuelPricePerGallon(_BaseNyserdaFuelPrice):
    def __init__(self, *args):
        super().__init__(*args, unit="gal")

    @property
    def native_value(self):
        return self._usd_per_gallon()

    @property
    def extra_state_attributes(self):
        return self._common_attrs()


class NyserdaFuelPricePerFt3(_BaseNyserdaFuelPrice):
    def __init__(self, *args):
        super().__init__(*args, unit="ft³")

    @property
    def native_value(self):
        price = self._usd_per_gallon()
        return None if price is None else _usd_per_gal_to_usd_per_ft3(price)

    @property
    def extra_state_attributes(self):
        return {**self._common_attrs(), "conversion": f"price_per_ft3 = price_per_gal / {PROPANE_VAPOR_FT3_PER_GAL}", "vapor_cubic_feet_per_liquid_gallon": PROPANE_VAPOR_FT3_PER_GAL}


class NyserdaFuelPricePerKWh(_BaseNyserdaFuelPrice):
    def __init__(self, *args):
        super().__init__(*args, unit="kWh")
        self._kwh_per_gal = KWH_PER_GAL_HEATING_OIL if self._fuel == FUEL_HEATING_OIL else KWH_PER_GAL_KEROSENE

    @property
    def native_value(self):
        price = self._usd_per_gallon()
        return None if price is None else _usd_per_gal_to_usd_per_kwh(price, self._kwh_per_gal)

    @property
    def extra_state_attributes(self):
        return {**self._common_attrs(), "energy_basis": "HHV", "kwh_per_gallon": self._kwh_per_gal}
