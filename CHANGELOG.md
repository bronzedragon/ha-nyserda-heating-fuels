# Changelog

## 0.1.4 (development)

- Distinguish all price sensor names by currency symbol and measurement unit ($/gal, $/ft³, $/kWh). Use US$ for non-USD system currency settings without relabeling or converting the actual USD values.
- Centralize generation of unit-qualified suggested entity IDs and preserve existing unique IDs.
- Document existing entity registry behavior and add naming regression tests.

- Add source registry and HTML table parser for heating fuels.
- Isolate fuel retrieval failures and close HTTP responses reliably.
- Add synthetic table regression tests; preserve entity IDs and pricing units.

## 0.1.3 (development)

- Correct propane vapor conversion using approximately 35.97 cubic feet per liquid gallon.
- Use 39.56 kWh/gal for kerosene and retain 40.7 kWh/gal for heating oil.
- Keep source prices in USD and preserve sensor unique IDs.
- Update manifest metadata and options flow compatibility.
- Add static conversion and region tests.

## 0.1.2

- Initial GitHub development baseline.
