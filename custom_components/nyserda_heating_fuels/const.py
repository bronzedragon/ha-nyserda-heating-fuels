DOMAIN = "nyserda_heating_fuels"

DEFAULT_SCAN_INTERVAL_HOURS = 12

CONF_SCAN_INTERVAL_HOURS = "scan_interval_hours"
CONF_HOME_REGION = "home_region"
CONF_ADDITIONAL_REGIONS = "additional_regions"
CONF_FUELS = "fuels"

FUEL_PROPANE = "propane"
FUEL_HEATING_OIL = "heating_oil"
FUEL_KEROSENE = "kerosene"

FUEL_CHOICES = [FUEL_HEATING_OIL, FUEL_KEROSENE, FUEL_PROPANE]

FUEL_LABELS = {
    FUEL_PROPANE: "Propane",
    FUEL_HEATING_OIL: "Heating Oil",
    FUEL_KEROSENE: "Kerosene",
}

URL_PROPANE = "https://www.nyserda.ny.gov/Energy-Prices/Propane/Monthly-Average-Propane-Prices"
URL_HEATING_OIL = "https://www.nyserda.ny.gov/Energy-Prices/Home-Heating-Oil/Monthly-Average-Home-Heating-Oil-Prices"
URL_KEROSENE = "https://www.nyserda.ny.gov/Energy-Prices/Kerosene/Monthly-Average-Kerosene-Prices"

FUEL_REGIONS = {
    FUEL_PROPANE: [
        "New York Statewide",
        "Long Island Region",
        "Middle Hudson Region",
        "Capital District Region",
        "North Country Region",
        "Central Region",
        "Western Region",
    ],
    FUEL_HEATING_OIL: [
        "New York Statewide",
        "Long Island Region",
        "New York City",
        "Lower Hudson Region",
        "Upper Hudson Region",
        "Capital District Region",
        "North Country Region",
        "Central Region",
        "Western Region",
    ],
    FUEL_KEROSENE: [
        "New York Statewide",
        "Middle Hudson Region",
        "Capital District Region",
        "North Country Region",
        "Central Region",
        "Western Region",
    ],
}

REGION_SLUGS = {
    "New York Statewide": "statewide",
    "Long Island Region": "long_island",
    "Middle Hudson Region": "mid_hudson",
    "Capital District Region": "capital_district",
    "North Country Region": "north_country",
    "Central Region": "central",
    "Western Region": "western",
    "New York City": "nyc",
    "Lower Hudson Region": "lower_hudson",
    "Upper Hudson Region": "upper_hudson",
}
