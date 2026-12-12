"""Parse published NYSERDA tables without flattening blank cells."""
from datetime import date
from html.parser import HTMLParser
import re


class PriceTables(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.tables = []
        self.text = []
        self.heading = ""
        self.heading_tag = None
        self.heading_parts = []
        self.rows = None
        self.row = None
        self.cell = None
        self.table_heading = ""

    def handle_starttag(self, tag, attrs):
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6") and self.rows is None:
            self.heading_tag = tag
            self.heading_parts = []
        elif tag == "table" and self.rows is None:
            self.rows = []
            self.table_heading = self.heading
        elif tag == "tr" and self.rows is not None:
            self.row = []
        elif tag in ("th", "td") and self.row is not None:
            self.cell = []

    def handle_data(self, data):
        self.text.append(data)
        if self.heading_tag:
            self.heading_parts.append(data)
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        if tag == self.heading_tag:
            self.heading = " ".join("".join(self.heading_parts).split())
            self.heading_tag = None
        elif tag in ("th", "td") and self.cell is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            self.rows.append(self.row)
            self.row = None
        elif tag == "table" and self.rows is not None:
            self.tables.append((self.table_heading, self.rows))
            self.rows = None


def _positive_price(value):
    if not re.fullmatch(r"\d+(?:\.\d+)?", value.strip()):
        return None
    number = float(value)
    return number if 0 < number < 100000 else None


def _key(value):
    return re.sub(r"[^a-z0-9]", "", value.casefold())


def _seasonal_latest(rows):
    # NYSERDA heating seasons run September through August.
    expected = ["sep", "oct", "nov", "dec", "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug"]
    candidates = []
    for row in rows:
        if len(row) == 13 and [v.casefold()[:3] for v in row[1:]] == expected:
            break
    else:
        return None
    for row in rows:
        if len(row) != 13:
            continue
        match = re.fullmatch(r"(\d{4})\s*[-–]\s*(\d{2}|\d{4})", row[0])
        if not match:
            continue
        year = int(match[1])
        if int(match[2]) not in ((year + 1) % 100, year + 1):
            continue
        for index, cell in enumerate(row[1:]):
            price = _positive_price(cell)
            month = (index + 8) % 12 + 1
            period = date(year + (index >= 4), month, 1)
            if price is not None and period <= date.today():
                candidates.append((period, price))
    return max(candidates, key=lambda item: item[0])[1] if candidates else None


def _calendar_latest(rows):
    """Find the newest observation in a months-by-years utility table."""
    months = {name: i for i, name in enumerate(
        ("january", "february", "march", "april", "may", "june",
         "july", "august", "september", "october", "november", "december"), 1)}
    years = None
    candidates = []
    for row in rows:
        if len(row) > 1 and all(re.fullmatch(r"\d{4}", cell) for cell in row[1:]):
            years = [int(cell) for cell in row[1:]]
            continue
        if years is None or len(row) != len(years) + 1:
            continue
        month = months.get(row[0].casefold())
        if month is None:
            continue
        for year, cell in zip(years, row[1:]):
            price = _positive_price(cell)
            if not 1900 <= year <= date.today().year:
                continue
            period = date(year, month, 1)
            if price is not None and period <= date.today():
                candidates.append((period, price))
    return max(candidates, key=lambda item: item[0])[1] if candidates else None


def parse_prices(html, source):
    parser = PriceTables()
    parser.feed(html)
    parser.close()
    prices = {}
    regions = {_key(region): region for region in source.regions}
    if source.layout == "regional_summary":
        for heading, rows in parser.tables:
            if _key(heading) != _key(source.marker):
                continue
            if not any(len(row) == 2 and _key(row[0]) == "region" and "centspergallon" in _key(row[1]) for row in rows):
                continue
            for row in rows:
                if len(row) == 2 and (region := regions.get(_key(row[0]))):
                    price = _positive_price(row[1])
                    if price is not None:
                        prices[region] = price
    elif source.layout == "seasonal_monthly":
        for heading, rows in parser.tables:
            region = regions.get(_key(heading))
            if _key(heading) == _key(source.marker):
                region = regions.get("newyorkstatewide")
            if region and (price := _seasonal_latest(rows)) is not None:
                prices[region] = price
    elif source.layout == "calendar_monthly":
        for heading, rows in parser.tables:
            if _key(heading) == _key(source.marker):
                price = _calendar_latest(rows)
                if price is not None:
                    prices["New York Statewide"] = price
    else:
        raise ValueError(f"Unsupported price layout: {source.layout}")
    if not prices:
        raise ValueError(f"No valid prices for {source.marker}")
    updated = re.search(r"Last updated:\s*(\d{1,2}/\d{1,2}/\d{4})", " ".join(parser.text), re.I)
    return prices, updated.group(1) if updated else None
