"""Opt-in live source smoke test, independent of Home Assistant."""
import importlib
import sys
import types
from pathlib import Path
from urllib.request import Request, urlopen

root = Path(__file__).resolve().parents[1] / "custom_components/nyserda_heating_fuels"
# Load source and parser modules without importing the HA integration initializer.
package = types.ModuleType("nyserda_smoke")
package.__path__ = [str(root)]
sys.modules[package.__name__] = package
sources = importlib.import_module("nyserda_smoke.sources")
parser = importlib.import_module("nyserda_smoke.price_parser")

headers = {
    "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) HomeAssistant/nyserda_heating_fuels Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.nyserda.ny.gov/Energy-Prices",
}

failed = False
for key, source in sources.PRICE_SOURCES.items():
    try:
        with urlopen(Request(source.url, headers=headers), timeout=25) as response:
            html = response.read().decode(response.headers.get_content_charset() or "utf-8")
        prices, updated = parser.parse_prices(html, source)
        missing = set(source.regions) - set(prices)
        print(f"{key}: {len(prices)} regional prices; published {updated}; missing={sorted(missing)}")
        if missing or not updated:
            failed = True
        for region, price in sorted(prices.items()):
            print(f"  {region}: {price} {source.native_unit}")
    except Exception as error:
        print(f"{key}: FAIL: {error}", file=sys.stderr)
        failed = True
sys.exit(int(failed))
