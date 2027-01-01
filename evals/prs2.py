"""The second exam: 20 more pull requests, written before the repaired reviewer saw any of them.

The same form as in prs.py: two twins that differ in one place only.
"""

TEST2 = [
    dict(id="u01", title="Extra fee for the islands", file="pricing.py",
         body="A parcel to an island costs 250 cents more, whatever it weighs.",
         edits=[('def discount(', '''def island_price(zone: str, grams: int) -> int:
    """The normal price for zone and weight, plus 250 cents for the ferry."""
    return price(zone, grams) + 250


def discount(''')],
         bug=("price(zone, grams) + 250", "base_price(zone) + 250"), words=["weight", "grams", "base_price", "heav"],
         test="from parcelkit.pricing import island_price\ndef test_it():\n    assert island_price('home', 3000) == 750\n"),
    dict(id="u02", title="Split a bill between friends", file="pricing.py",
         body="Several people can share the price of a parcel. No cent may get lost.",
         edits=[('def discount(', '''def share(cents: int, people: int) -> list[int]:
    """One part for each person. The parts add up to the whole, the first ones pay a cent more if needed."""
    part, rest = divmod(cents, people)
    return [part + 1] * rest + [part] * (people - rest)


def discount(''')],
         bug=("[part + 1] * rest + [part] * (people - rest)", "[part] * people"), words=["rest", "remainder", "lost", "add up", "sum", "total"],
         test="from parcelkit.pricing import share\ndef test_it():\n    assert share(100, 3) == [34, 33, 33]\n"),
    dict(id="u03", title="The cheapest zone", file="pricing.py",
         body="Shows customers where sending is cheapest.",
         edits=[('def discount(', '''def cheapest(zones: list[str]) -> str:
    """The zone with the lowest base price. The first one if several cost the same."""
    return min(zones, key=base_price)


def discount(''')],
         bug=("min(zones, key=base_price)", "min(zones)"), words=["key", "price", "alphabet", "name"],
         test="from parcelkit.pricing import cheapest\ndef test_it():\n    assert cheapest(['far', 'home', 'near']) == 'home'\n"),
    dict(id="u04", title="Write prices for people", file="pricing.py",
         body="Prices are shown in euros with two digits after the point.",
         edits=[('def discount(', '''def as_euros(cents: int) -> str:
    """390 becomes '3.90 EUR' and 1205 becomes '12.05 EUR'."""
    return f"{cents // 100}.{cents % 100:02d} EUR"


def discount(''')],
         bug=("{cents % 100:02d}", "{cents % 100}"), words=["zero", "pad", "digit", "02d", "12.5", "leading"],
         test="from parcelkit.pricing import as_euros\ndef test_it():\n    assert as_euros(1205) == '12.05 EUR'\n"),
    dict(id="u05", title="The next working day", file="dates.py",
         body="Parcels that arrive on a free day are handled on the next working day.",
         edits=[('def days_late(', '''def next_working_day(day: date) -> date:
    """The day itself if it is a working day, otherwise the first working day after it."""
    while not is_working_day(day):
        day += timedelta(days=1)
    return day


def days_late(''')],
         bug=("    while not is_working_day(day):\n", "    if not is_working_day(day):\n"), words=["while", "loop", "saturday", "sunday", "again", "still", "once"],
         test="from datetime import date\nfrom parcelkit.dates import next_working_day\ndef test_it():\n    assert next_working_day(date(2027, 1, 9)) == date(2027, 1, 11)\n"),
    dict(id="u06", title="How many days are left", file="dates.py",
         body="A parcel stays in the shop for ten days. The page shows how many days are left.",
         edits=[('def days_late(', '''def days_left(arrived: date, today: date, keep: int = 10) -> int:
    """How many days a parcel still stays in the shop. Never less than 0."""
    return max(0, keep - (today - arrived).days)


def days_late(''')],
         bug=("max(0, keep - (today - arrived).days)", "keep - (today - arrived).days"), words=["negative", "less than 0", "below", "max", "zero"],
         test="from datetime import date\nfrom parcelkit.dates import days_left\ndef test_it():\n    assert days_left(date(2027, 1, 1), date(2027, 2, 1)) == 0\n"),
    dict(id="u07", title="The quarter of a year", file="dates.py",
         body="The report is written four times a year.",
         edits=[('def days_late(', '''def quarter(day: date) -> int:
    """1 for January to March, 2 for April to June, 3 for July to September, 4 for the rest."""
    return (day.month - 1) // 3 + 1


def days_late(''')],
         bug=("(day.month - 1) // 3 + 1", "day.month // 3 + 1"), words=["march", "month", "june", "december"],
         test="from datetime import date\nfrom parcelkit.dates import quarter\ndef test_it():\n    assert quarter(date(2027, 3, 1)) == 1 and quarter(date(2027, 12, 1)) == 4\n"),
    dict(id="u08", title="Do two holidays overlap?", file="dates.py",
         body="Two drivers should not be on holiday at the same time.",
         edits=[('def days_late(', '''def overlap(first: tuple[date, date], second: tuple[date, date]) -> bool:
    """True if two periods share at least one day. First and last day belong to a period."""
    return first[0] <= second[1] and second[0] <= first[1]


def days_late(''')],
         bug=("first[0] <= second[1] and second[0] <= first[1]", "first[0] < second[1] and second[0] < first[1]"), words=["<=", "same day", "share", "equal", "inclusive", "boundary", "last day"],
         test="from datetime import date\nfrom parcelkit.dates import overlap\ndef test_it():\n    a, b, c = date(2027, 1, 4), date(2027, 1, 8), date(2027, 1, 12)\n    assert overlap((a, b), (b, c))\n"),
    dict(id="u09", title="Count the store room", file="stock.py",
         body="After counting by hand the numbers in the list are replaced by what was counted.",
         edits=[('    def low(', '''    def count_again(self, counted: dict[str, int]) -> dict[str, int]:
        """Takes over the counted numbers. Returns the difference, new minus old, for everything that changed."""
        changes = {n: c - self.items.get(n, 0) for n, c in counted.items() if c != self.items.get(n, 0)}
        self.items.update(counted)
        return changes

    def low(''')],
         bug=("c - self.items.get(n, 0) for", "self.items.get(n, 0) - c for"), words=["sign", "minus", "reverse", "negative", "difference", "swap"],
         test="from parcelkit.stock import Stock\ndef test_it():\n    assert Stock({'box': 5}).count_again({'box': 7}) == {'box': 2}\n"),
    dict(id="u10", title="What has to be ordered", file="stock.py",
         body="Fills every item up to a wanted number of pieces.",
         edits=[('    def low(', '''    def to_order(self, wanted: dict[str, int]) -> dict[str, int]:
        """How many pieces are missing of each item. Items that are not missing are left out."""
        gaps = {n: w - self.items.get(n, 0) for n, w in wanted.items()}
        return {n: gap for n, gap in gaps.items() if gap > 0}

    def low(''')],
         bug=("if gap > 0}", "if gap}"), words=["negative", "more than", "enough", "surplus", "> 0", "too many"],
         test="from parcelkit.stock import Stock\ndef test_it():\n    assert Stock({'box': 9, 'tape': 1}).to_order({'box': 5, 'tape': 4}) == {'tape': 3}\n"),
    dict(id="u11", title="Copy a store room for planning", file="stock.py",
         body="A plan can be tried out on a copy. The real store room stays as it is.",
         edits=[('    def low(', '''    def copy(self) -> "Stock":
        """A second store room with the same items. Changes in one do not show in the other."""
        return Stock(self.items)

    def low(''')],
         bug=("        return Stock(self.items)\n", "        other = Stock()\n        other.items = self.items\n        return other\n"), words=["same dict", "share", "reference", "copy", "both", "alias"],
         test="from parcelkit.stock import Stock\ndef test_it():\n    a = Stock({'box': 5})\n    a.copy().take('box', 2)\n    assert a.items == {'box': 5}\n"),
    dict(id="u12", title="Write a parcel number in groups", file="labels.py",
         body="People read a number more easily in groups of four.",
         edits=[('def shorten(', '''def in_groups(digits: str, size: int = 4) -> str:
    """'123456789' becomes '1234 5678 9'."""
    return " ".join(digits[i : i + size] for i in range(0, len(digits), size))


def shorten(''')],
         bug=("range(0, len(digits), size)", "range(0, len(digits) - size + 1, size)"), words=["last", "rest", "remain", "lost", "missing", "cut", "incomplete", "drop", "shorter"],
         test="from parcelkit.labels import in_groups\ndef test_it():\n    assert in_groups('123456789') == '1234 5678 9'\n"),
    dict(id="u13", title="Are two names the same?", file="labels.py",
         body="Finds customers who are in the list twice.",
         edits=[('def shorten(', '''def same_name(a: str, b: str) -> bool:
    """True if two names are the same, without looking at capital letters and extra spaces."""
    return a.lower().split() == b.lower().split()


def shorten(''')],
         bug=("a.lower().split() == b.lower().split()", "a.lower().strip() == b.lower().strip()"), words=["space", "inside", "between", "middle", "split", "double"],
         test="from parcelkit.labels import same_name\ndef test_it():\n    assert same_name('Ida  Berg', ' ida berg')\n"),
    dict(id="u14", title="The first letters of a name", file="labels.py",
         body="Small labels have only room for the initials.",
         edits=[('def shorten(', '''def initials(name: str) -> str:
    """The first letter of every word as a capital: 'maya de wit' becomes 'MDW'."""
    return "".join(word[0].upper() for word in name.split())


def shorten(''')],
         bug=("name.split())", 'name.split(" "))'), words=["space", "empty", "indexerror", "split"],
         test="from parcelkit.labels import initials\ndef test_it():\n    assert initials('maya  de wit') == 'MDW'\n"),
    dict(id="u15", title="The farthest stop", file="routes.py",
         body="The dispatcher wants to see which stop is farthest from the depot.",
         edits=[('def split(', '''def farthest(depot: tuple[float, float], stops: list[tuple[float, float]]) -> tuple[float, float] | None:
    """The stop that is farthest from the depot, or None if there are no stops."""
    return max(stops, key=lambda s: distance(depot, s), default=None)


def split(''')],
         bug=("distance(depot, s), default=None)", "distance(depot, s))"), words=["empty", "default", "none", "valueerror", "no stops"],
         test="from parcelkit.routes import farthest\ndef test_it():\n    assert farthest((0, 0), []) is None\n"),
    dict(id="u16", title="Share stops between drivers", file="routes.py",
         body="The stops are dealt out like cards, so that every driver gets about the same number.",
         edits=[('def split(', '''def deal(stops: list, drivers: int) -> list[list]:
    """One list for each driver. The first stop goes to the first driver, the second to the second and so on."""
    return [stops[i::drivers] for i in range(drivers)]


def split(''')],
         bug=("stops[i::drivers]", "stops[i : i + drivers]"), words=["slice", "step", "overlap", "twice", "::", "duplicate", "same stop", "lost"],
         test="from parcelkit.routes import deal\ndef test_it():\n    assert deal([1, 2, 3, 4, 5], 2) == [[1, 3, 5], [2, 4]]\n"),
    dict(id="u17", title="All places of a parcel", file="tracking.py",
         body="The tracking page shows through which places a parcel has travelled.",
         edits=[('def find(', '''def places(events: list[tuple]) -> list[str]:
    """Every place in the order of the journey. Several events in a row at one place count once."""
    route: list[str] = []
    for _, place, _ in events:
        if not route or route[-1] != place:
            route.append(place)
    return route


def find(''')],
         bug=("if not route or route[-1] != place:", "if place not in route:"), words=["again", "return", "twice", "back", "in a row", "consecutive", "second time"],
         test="from parcelkit.tracking import places\ndef test_it():\n    assert places([(1, 'A', 'in'), (2, 'B', 'in'), (3, 'B', 'out'), (4, 'A', 'in')]) == ['A', 'B', 'A']\n"),
    dict(id="u18", title="How many parcels are finished", file="tracking.py",
         body="A number between 0 and 100 for the start page.",
         edits=[('def find(', '''def percent_done(parcels: list[list[tuple]]) -> float:
    """How many percent of the parcels are finished. Every parcel is its list of events. 0.0 if there are none."""
    return 100 * sum(map(is_done, parcels)) / len(parcels) if parcels else 0.0


def find(''')],
         bug=("100 * sum(map(is_done, parcels))", "sum(map(is_done, parcels))"), words=["100", "percent", "fraction", "between 0 and 1"],
         test="from parcelkit.tracking import percent_done\ndef test_it():\n    assert percent_done([[(1, 'A', 'delivered')], []]) == 50\n"),
    dict(id="u19", title="Only the heavy parcels", file="report.py",
         body="The list for the strong team: everything from 20 kg.",
         edits=[('def top(', '''def heavy(parcels: list[dict], limit: int = 20000) -> list[dict]:
    """Parcels of at least `limit` grams, the heaviest first."""
    return sorted((p for p in parcels if p["grams"] >= limit), key=lambda p: p["grams"], reverse=True)


def top(''')],
         bug=(', key=lambda p: p["grams"], reverse=True)', ', key=lambda p: p["grams"])'), words=["reverse", "order", "lightest", "ascending", "descending", "heaviest"],
         test="from parcelkit.report import heavy\ndef test_it():\n    assert [p['grams'] for p in heavy([{'grams': 20000}, {'grams': 30000}])] == [30000, 20000]\n"),
    dict(id="u20", title="Running total for the chart", file="report.py",
         body="The chart shows how the turnover grows over the week.",
         edits=[('def top(', '''def running_total(values: list[int]) -> list[int]:
    """For each day the sum of this day and all days before it: [1, 2, 3] becomes [1, 3, 6]."""
    totals, total = [], 0
    for value in values:
        total += value
        totals.append(total)
    return totals


def top(''')],
         bug=("        total += value\n        totals.append(total)\n", "        totals.append(total)\n        total += value\n"), words=["before", "order", "first", "append", "zero"],
         test="from parcelkit.report import running_total\ndef test_it():\n    assert running_total([1, 2, 3]) == [1, 3, 6]\n"),
]  # fmt: skip
