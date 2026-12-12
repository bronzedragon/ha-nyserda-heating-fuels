# NYSERDA Energy Prices

Home Assistant integration for NYSERDA regional heating oil, kerosene, and propane prices, with configurable fuel and region selection and Energy Dashboard cost tracking.

**Development version: 0.2.0.** Runtime and Energy Dashboard compatibility are pending verification.

## Installation

For manual installation, copy the `custom_components/nyserda_heating_fuels` directory into your Home Assistant configuration's `custom_components` directory and restart Home Assistant. Add NYSERDA Energy Prices under Settings > Devices & services.

For HACS, add this repository as a custom integration repository once a validated release is available.

## Configuration

Select the fuels, polling interval (default 12 hours), and preferred region. Additional regions can be selected through integration options. Regions are offered when at least one selected source supports them. Each source uses the preferred region if supported, otherwise statewide data when available; otherwise no automatic substitute region is selected. Additional regions are included only where supported.

## Upgrade compatibility

The display name has changed to NYSERDA Energy Prices. The internal domain, repository, configuration keys, and existing sensor unique IDs are unchanged. Existing config-entry titles and user entity customizations may retain their old names. Do not remove and recreate the integration to rename it.

## Price sensors

| Fuel | Base unit | Derived unit | Conversion |
| --- | --- | --- | --- |
| Propane | USD/gal | USD/ft³ | Divide by 35.97 |
| Heating oil | USD/gal | USD/kWh | Divide by 40.7 |
| Kerosene | USD/gal | USD/kWh | Divide by 39.56 |

All prices are denominated in USD. Propane cubic feet refer to vapor, not liquid volume. The vapor expansion factor is approximate and depends on temperature and pressure. Energy factors are approximate higher heating values. Match the consumption meter's measurement basis before using derived prices for cost calculations.

### Sensor names and entity IDs

Each price sensor includes its currency symbol and unit in the friendly name, for example `Propane $/gal (Capital District Region)` and `Propane $/ft³ (Capital District Region)`. If Home Assistant is configured for a currency other than USD, the label uses `US# NYSERDA Heating Fuels

Home Assistant integration for NYSERDA regional heating oil, kerosene, and propane prices, with configurable fuel and region selection and Energy Dashboard cost tracking.

**Development version: 0.1.4.** Runtime and Energy Dashboard compatibility are pending verification.

## Installation

For manual installation, copy the `custom_components/nyserda_heating_fuels` directory into your Home Assistant configuration's `custom_components` directory and restart Home Assistant. Add NYSERDA Heating Fuels under Settings > Devices & services.

For HACS, add this repository as a custom integration repository once a validated release is available.

## Configuration

Select the fuels, polling interval (default 12 hours), and preferred region. Additional regions can be selected through integration options. Regions are restricted to those common to the selected fuels.

## Price sensors

| Fuel | Base unit | Derived unit | Conversion |
| --- | --- | --- | --- |
| Propane | USD/gal | USD/ft³ | Divide by 35.97 |
| Heating oil | USD/gal | USD/kWh | Divide by 40.7 |
| Kerosene | USD/gal | USD/kWh | Divide by 39.56 |

All prices are denominated in USD. Propane cubic feet refer to vapor, not liquid volume. The vapor expansion factor is approximate and depends on temperature and pressure. Energy factors are approximate higher heating values. Match the consumption meter's measurement basis before using derived prices for cost calculations.

### Sensor names and entity IDs

 to avoid suggesting an exchange-rate conversion. Sensor values and native units remain USD; currency conversion is not performed.

Suggested entity IDs use unit suffixes `_price_gal`, `_price_ft3`, and `_price_kwh`. For example, `sensor.nyserda_propane_capital_district_price_ft3`.

Upgrading from v0.1.3 preserves unique IDs and existing entity registry assignments. Home Assistant retains existing entity IDs and user-defined name overrides. To change an older entity ID, edit the entity in Settings > Devices & services > Entities and verify references in the Energy Dashboard, automations and dashboards afterward. Do not delete the config entry simply to rename sensors.

## Data source

[NYSERDA Energy Prices](https://www.nyserda.ny.gov/Energy-Prices). Regional survey averages are not necessarily the price charged by an individual supplier.

## Development

GitHub Actions runs Hassfest, HACS validation, Python syntax and JSON checks, and dependency-free calculation tests. These do not replace Home Assistant runtime testing.

### Live source validation

Run **Live NYSERDA source validation** in GitHub Actions using **Run workflow**, or execute `python scripts/check_live_sources.py` from the repository root. This separate network check tests active heating fuel sources without Home Assistant. It fails when a source or expected region is missing; HTTP access from the runner does not guarantee access from a Home Assistant host.

### Expansion roadmap

Electricity and natural gas series for residential, commercial, and industrial consumers are cataloged for future activation. Their monthly table parser is under test; these sources are not yet selectable in the integration. Native price units and sector metadata must be preserved when integrating the utility sensors.

See [CHANGELOG.md](CHANGELOG.md) for version history.

## License

MIT.
