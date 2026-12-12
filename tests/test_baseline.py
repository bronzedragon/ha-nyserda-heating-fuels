"""Static, dependency-free tests of integration calculation helpers."""
import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1] / "custom_components/nyserda_heating_fuels"

def load_helpers(filename, names, namespace=None):
    tree = ast.parse((ROOT / filename).read_text())
    nodes = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names or isinstance(n, ast.Assign) and all(isinstance(t, ast.Name) and t.id in names for t in n.targets)]
    ns = dict(namespace or {})
    exec(compile(ast.Module(body=nodes, type_ignores=[]), filename, "exec"), ns)
    return ns

class ConversionTests(unittest.TestCase):
    def test_prices(self):
        ns = load_helpers("sensor.py", {"PROPANE_VAPOR_FT3_PER_GAL", "KWH_PER_GAL_HEATING_OIL", "KWH_PER_GAL_KEROSENE", "_cents_to_usd", "_usd_per_gal_to_usd_per_ft3", "_usd_per_gal_to_usd_per_kwh"})
        self.assertEqual(ns["_cents_to_usd"](350), 3.5)
        self.assertAlmostEqual(ns["_usd_per_gal_to_usd_per_ft3"](3.5), 3.5 / 35.97, places=6)
        for key, factor in [("KWH_PER_GAL_HEATING_OIL", 40.7), ("KWH_PER_GAL_KEROSENE", 39.56)]:
            self.assertEqual(ns[key], factor)
            self.assertAlmostEqual(ns["_usd_per_gal_to_usd_per_kwh"](3.5, ns[key]), 3.5 / factor, places=6)

    def test_regions(self):
        ns = {}
        exec(compile((ROOT / "const.py").read_text(), "const.py", "exec"), ns)
        ns = load_helpers("config_flow.py", {"normalize_fuels", "valid_regions_for_fuels"}, ns)
        regions = ns["valid_regions_for_fuels"](["propane", "heating_oil", "kerosene"])
        self.assertEqual(regions[0], "New York Statewide")
        self.assertEqual(set(regions), set.intersection(*(set(v) for v in ns["FUEL_REGIONS"].values())))
        self.assertEqual(ns["normalize_fuels"]([]), ["propane"])
        self.assertNotIn("New York City", regions)

class PriceIdentityTests(unittest.TestCase):
    def test_unit_qualified_names_and_stable_ids(self):
        ns = {}
        exec(compile((ROOT / "const.py").read_text(), "const.py", "exec"), ns)
        ns = load_helpers("sensor.py", {"_region_slug", "_price_identity"}, ns)
        region = "Capital District Region"
        cases = [
            ("propane", "Propane", "gal", "gal"),
            ("propane", "Propane", "ft³", "ft3"),
            ("heating_oil", "Heating Oil", "gal", "gal"),
            ("heating_oil", "Heating Oil", "kWh", "kwh"),
            ("kerosene", "Kerosene", "gal", "gal"),
            ("kerosene", "Kerosene", "kWh", "kwh"),
        ]
        identities = []
        for fuel, label, unit, suffix in cases:
            with self.subTest(fuel=fuel, unit=unit):
                name, object_id, unique_id = ns["_price_identity"]("entry", fuel, region, unit)
                key = f"{fuel}_capital_district_price_{suffix}"
                self.assertEqual(name, f"{label} $/{unit} ({region})")
                self.assertEqual(object_id, f"nyserda_{key}")
                self.assertEqual(unique_id, f"entry_{key}")
                identities.append((name, object_id, unique_id))
        for column in zip(*identities):
            self.assertEqual(len(set(column)), len(cases))

    def test_non_usd_system_preserves_source_currency_and_ids(self):
        ns = {}
        exec(compile((ROOT / "const.py").read_text(), "const.py", "exec"), ns)
        ns = load_helpers("sensor.py", {"_region_slug", "_price_identity"}, ns)
        identity = ns["_price_identity"]
        args = ("entry", "propane", "Capital District Region", "ft³")
        usd = identity(*args, "USD")
        for currency in ("EUR", "CAD", "GBP", "JPY"):
            with self.subTest(currency=currency):
                other = identity(*args, currency)
                self.assertEqual(other[0], "Propane US$/ft³ (Capital District Region)")
                self.assertEqual(other[1:], usd[1:])

    def test_sensor_classes_pass_expected_units(self):
        tree = ast.parse((ROOT / "sensor.py").read_text())
        expected = {
            "NyserdaFuelPricePerGallon": "gal",
            "NyserdaFuelPricePerFt3": "ft³",
            "NyserdaFuelPricePerKWh": "kWh",
        }
        for node in tree.body:
            if isinstance(node, ast.ClassDef) and node.name in expected:
                init = next(n for n in node.body if isinstance(n, ast.FunctionDef) and n.name == "__init__")
                calls = [n for n in ast.walk(init) if isinstance(n, ast.Call)]
                units = [kw.value.value for call in calls for kw in call.keywords if kw.arg == "unit" and isinstance(kw.value, ast.Constant)]
                self.assertEqual(units, [expected.pop(node.name)])
        self.assertFalse(expected)
