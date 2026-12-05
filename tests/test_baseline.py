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
