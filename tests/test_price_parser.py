"""Synthetic fixtures matching NYSERDA's published table layouts."""
import importlib.util
from datetime import date
from pathlib import Path
from types import SimpleNamespace
import unittest

path = Path(__file__).resolve().parents[1] / "custom_components/nyserda_heating_fuels/price_parser.py"
spec = importlib.util.spec_from_file_location("price_parser", path)
parser = importlib.util.module_from_spec(spec)
spec.loader.exec_module(parser)


def table(rows):
    return "<table>" + "".join(
        "<tr>" + "".join(f"<td>{cell}</td>" for cell in row) + "</tr>"
        for row in rows
    ) + "</table>"


class ParserTests(unittest.TestCase):
    def test_summary_and_missing_values(self):
        source = SimpleNamespace(
            layout="regional_summary", marker="Latest Surveyed Propane Prices",
            regions=("New York Statewide", "Capital District Region", "Western Region"),
        )
        html = "<p>Last updated: 12/09/2026</p><h2>Latest Surveyed Propane Prices</h2>"
        html += table([
            ["Region", "Price (cents per gallon):"],
            ["<a>New York Statewide</a>", "372.4"],
            ["Capital District Region", "362.5"],
            ["Western Region", "N/A"],
        ])
        html += "<h2>Historical data</h2>" + table([["Western Region", "120"]])
        prices, updated = parser.parse_prices(html, source)
        self.assertEqual(prices, {"New York Statewide": 372.4, "Capital District Region": 362.5})
        self.assertEqual(updated, "12/09/2026")

    def test_seasonal_regions_and_blank_cells(self):
        source = SimpleNamespace(
            layout="seasonal_monthly", marker="Latest Monthly Average Home Heating Oil Prices",
            regions=("New York Statewide", "Capital District Region"),
        )
        year = date.today().year - 2
        header = ["", "Sept.", "Oct.", "Nov.", "Dec.", "Jan.", "Feb.", "Mar.", "Apr.", "May", "June", "July", "Aug."]
        season = f"{year}-{(year+1)%100:02d}"
        old = f"{year-1}-{year%100:02d}"
        html = f"<h2>{source.marker}</h2>" + table([
            header, [season, "400", "", "410"] + ["&nbsp;"] * 9,
            [old] + ["999"] * 12,
        ])
        html += "<h2>Capital District Region</h2>" + table([
            header, [season, "380", "390", "N/A"] + [""] * 9,
        ])
        self.assertEqual(parser.parse_prices(html, source)[0],
                         {"New York Statewide": 410, "Capital District Region": 390})

    def test_unrelated_table_rejected(self):
        source = SimpleNamespace(layout="regional_summary", marker="Latest Surveyed Propane Prices",
                                 regions=("New York Statewide",))
        with self.assertRaises(ValueError):
            parser.parse_prices("<h2>Unrelated</h2>" + table([["New York Statewide", "300"]]), source)


class CalendarParserTests(unittest.TestCase):
    def test_newest_populated_month_not_first_row_or_highest_price(self):
        year = date.today().year - 1
        source = SimpleNamespace(layout="calendar_monthly", marker="New York - Statewide",
                                 regions=("New York Statewide",))
        html = "<h2>New York - Statewide</h2>" + table([
            ["", str(year - 1), str(year)],
            ["December", "999.99", "&nbsp;"],
            ["February", "80", "19.25"],
            ["January", "50", "21.10"],
            ["March", "75", "N/A"],
            ["Annual Average", "500", "500"],
        ])
        self.assertEqual(parser.parse_prices(html, source)[0],
                         {"New York Statewide": 19.25})

    def test_missing_utility_prices_rejected(self):
        year = date.today().year - 1
        source = SimpleNamespace(layout="calendar_monthly", marker="New York - Statewide",
                                 regions=("New York Statewide",))
        html = "<h2>New York - Statewide</h2>" + table([
            ["", str(year)], ["January", "N/A"],
        ])
        with self.assertRaises(ValueError):
            parser.parse_prices(html, source)
