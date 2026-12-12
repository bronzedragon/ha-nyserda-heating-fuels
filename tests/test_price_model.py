"""Regression tests for the energy-price observation model."""
import importlib.util
from pathlib import Path
import sys
import unittest

path = Path(__file__).resolve().parents[1] / "custom_components/nyserda_heating_fuels/price_model.py"
spec = importlib.util.spec_from_file_location("nyserda_price_model", path)
model = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = model
spec.loader.exec_module(model)


class PriceModelTests(unittest.TestCase):
    def test_source_units(self):
        for value, unit, expected, expected_unit in (
            (350, "cents/gal", 3.5, "USD/gal"),
            (24.75, "cents/kWh", 0.2475, "USD/kWh"),
            (18.42, "USD/MCF", 18.42, "USD/MCF"),
        ):
            with self.subTest(unit=unit):
                observation = model.PriceObservation(value, unit)
                self.assertEqual(observation.usd_value, expected)
                self.assertEqual(observation.usd_unit, expected_unit)

    def test_invalid_source_values(self):
        for value, unit in (
            (float("nan"), "cents/gal"), (float("inf"), "cents/gal"),
            (-1, "cents/gal"), (0, "cents/gal"), (5, "unknown"),
        ):
            with self.subTest(value=value, unit=unit):
                with self.assertRaises(ValueError):
                    model.PriceObservation(value, unit)

    def test_independent_regions(self):
        statewide = "New York Statewide"
        capital = "Capital District Region"
        city = "New York City"
        western = "Western Region"
        self.assertEqual(model.selected_regions([statewide, capital, western], city, [western, western, city]), [statewide, western])
        self.assertEqual(model.selected_regions([statewide, city, capital], city, [capital, city]), [city, capital])
        self.assertEqual(model.selected_regions([statewide], capital, [western]), [statewide])
        self.assertEqual(model.selected_regions([western], city, []), [])
        self.assertEqual(model.selected_regions([], city, [western]), [])
