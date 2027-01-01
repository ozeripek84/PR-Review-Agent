"""The exam: 25 pull requests to the small package in evals/base, each in two versions.

The twins differ in one place only. The clean twin does what its title says; the other one has one
bug. A reviewer that comments on both twins has not seen the bug, it has only talked.

edits: (old text, new text) in `file`. bug: (right text, wrong text) inside the new code.
words: a comment about the bug must use one of them. test: passes for the clean twin, fails for the other.
"""

DEV = [
    dict(id="p1", title="Free delivery from 50 euros", file="pricing.py",
         body="Orders of 50 euros or more are delivered for free.",
         edits=[('def discount(', '''def delivery_price(order_cents: int, zone: str) -> int:
    """Delivery is free for orders of 50 euros or more."""
    if order_cents >= 5000:
        return 0
    return base_price(zone)


def discount(''')],
         bug=("order_cents >= 5000", "order_cents > 5000"), words=[">=", "50", "exactly", "equal", "boundary"],
         test="from parcelkit.pricing import delivery_price\ndef test_it():\n    assert delivery_price(5000, 'home') == 0\n"),
    dict(id="p2", title="Report the share of each zone", file="report.py",
         body="Adds a helper that turns counts into shares.",
         edits=[('def top(', '''def shares(counts: dict) -> dict:
    """Each count as a part of the whole, from 0 to 1. An empty report gives an empty result."""
    total = sum(counts.values())
    return {k: v / total for k, v in counts.items()} if total else {}


def top(''')],
         bug=(" if total else {}", ""), words=["zero", "empty", "division", "0"],
         test="from parcelkit.report import shares\ndef test_it():\n    assert shares({'a': 0}) == {}\n"),
    dict(id="p3", title="Move items between two store rooms", file="stock.py",
         body="A store room can now hand items to another one.",
         edits=[('    def low(', '''    def move(self, other: "Stock", name: str, count: int) -> None:
        """Moves items to another store room. If there are not enough: ValueError, and nothing changes."""
        self.take(name, count)
        other.add(name, count)

    def low(''')],
         bug=("        self.take(name, count)\n        other.add(name, count)", "        other.add(name, count)\n        self.take(name, count)"),
         words=["order", "before", "raise", "not enough", "fail", "first"],
         test="from parcelkit.stock import Stock\ndef test_it():\n    a, b = Stock({'box': 1}), Stock()\n    try:\n        a.move(b, 'box', 5)\n    except ValueError:\n        pass\n    assert b.items == {}\n"),
    dict(id="p4", title="Show the last place of a parcel", file="tracking.py",
         body="The customer page needs the place of the newest event.",
         edits=[('def is_done(', '''def last_place(events: list[tuple]) -> str:
    """Where the parcel is now, or 'unknown' if nothing has happened yet."""
    last = latest(events)
    return last[1] if last else "unknown"


def is_done(''')],
         bug=('last[1] if last else "unknown"', "last[1]"), words=["none", "empty", "unknown", "no event"],
         test="from parcelkit.tracking import last_place\ndef test_it():\n    assert last_place([]) == 'unknown'\n"),
    dict(id="p5", title="Count the weekend days in a period", file="dates.py",
         body="Needed for the overtime report.",
         edits=[('def days_late(', '''def weekend_days(first: date, last: date) -> int:
    """How many Saturdays and Sundays lie between two days, both included."""
    days = (last - first).days + 1
    return sum((first + timedelta(days=i)).weekday() >= 5 for i in range(days))


def days_late(''')],
         bug=(".days + 1", ".days"), words=["last", "includ", "off-by-one", "off by one", "+ 1"],
         test="from datetime import date\nfrom parcelkit.dates import weekend_days\ndef test_it():\n    assert weekend_days(date(2027, 1, 4), date(2027, 1, 10)) == 2\n"),
]  # fmt: skip

TEST = [
    dict(id="t01", title="Insurance for parcels", file="pricing.py",
         body="Insurance costs 1 percent of the value, but at least 100 cents and at most 2000 cents.",
         edits=[('def discount(', '''def insurance(value_cents: int) -> int:
    """1 percent of the value, at least 100 and at most 2000 cents."""
    return min(2000, max(100, round(value_cents / 100)))


def discount(''')],
         bug=("min(2000, max(100, ", "max(2000, min(100, "), words=["min", "max", "swap", "always", "2000"],
         test="from parcelkit.pricing import insurance\ndef test_it():\n    assert insurance(50000) == 500\n"),
    dict(id="t02", title="Price for several parcels at once", file="pricing.py",
         body="From the third parcel on, each parcel costs half. The first two cost the full price.",
         edits=[('def discount(', '''def bundle_price(zone: str, weights: list[int]) -> int:
    """The first two parcels at full price, every further parcel at half price."""
    total = 0
    for i, grams in enumerate(weights):
        cents = price(zone, grams)
        total += cents if i < 2 else discount(cents, 50)
    return total


def discount(''')],
         bug=("if i < 2", "if i <= 2"), words=["third", "<", "first two", "index", "off-by-one", "off by one"],
         test="from parcelkit.pricing import bundle_price\ndef test_it():\n    assert bundle_price('home', [500, 500, 500]) == 975\n"),
    dict(id="t03", title="Discount codes", file="pricing.py",
         body="A discount code gives a number of percent off. An unknown code gives nothing off and is no error.",
         edits=[('ZONES = {', 'CODES = {"SPRING": 10, "FRIEND": 25}\nZONES = {'), ('def discount(', '''def with_code(cents: int, code: str) -> int:
    """The price after a discount code. Small and capital letters are the same, unknown codes do nothing."""
    return discount(cents, CODES.get(code.strip().upper(), 0))


def discount(''')],
         bug=("CODES.get(code.strip().upper(), 0)", "CODES[code.strip().upper()]"), words=["keyerror", "unknown", "missing", "get("],
         test="from parcelkit.pricing import with_code\ndef test_it():\n    assert with_code(1000, 'nope') == 1000\n"),
    dict(id="t04", title="Working days between two dates", file="dates.py",
         body="Counts the working days after the first day, up to and including the last day.",
         edits=[('def days_late(', '''def working_days_between(first: date, last: date) -> int:
    """Working days after `first`, up to and including `last`."""
    count, day = 0, first
    while day < last:
        day += timedelta(days=1)
        if is_working_day(day):
            count += 1
    return count


def days_late(''')],
         bug=("        day += timedelta(days=1)\n        if is_working_day(day):\n            count += 1\n    return count",
              "        if is_working_day(day):\n            count += 1\n        day += timedelta(days=1)\n    return count"),
         words=["first", "last", "includ", "order", "before", "start"],
         test="from datetime import date\nfrom parcelkit.dates import working_days_between\ndef test_it():\n    assert working_days_between(date(2027, 1, 8), date(2027, 1, 11)) == 1\n    assert working_days_between(date(2027, 1, 10), date(2027, 1, 11)) == 1\n"),
    dict(id="t05", title="Last day to complain", file="dates.py",
         body="A customer can complain until 14 days after the delivery.",
         edits=[('def days_late(', '''def can_complain(delivered: date, today: date) -> bool:
    """True until 14 days after the delivery. The 14th day still counts."""
    return timedelta(0) <= today - delivered <= timedelta(days=14)


def days_late(''')],
         bug=("timedelta(days=14)", "timedelta(hours=14)"), words=["hours", "days"],
         test="from datetime import date\nfrom parcelkit.dates import can_complain\ndef test_it():\n    assert can_complain(date(2027, 1, 4), date(2027, 1, 10))\n"),
    dict(id="t06", title="Is it a leap year?", file="dates.py",
         body="Needed for the yearly plan.",
         edits=[('def days_late(', '''def is_leap_year(year: int) -> bool:
    """Every fourth year, but not every hundredth, except every four hundredth."""
    return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)


def days_late(''')],
         bug=(" and (year % 100 != 0 or year % 400 == 0)", ""), words=["100", "400", "century", "1900", "2100"],
         test="from parcelkit.dates import is_leap_year\ndef test_it():\n    assert not is_leap_year(2100) and is_leap_year(2000)\n"),
    dict(id="t07", title="Take several items at once", file="stock.py",
         body="Takes a whole list of items. If one of them is missing, nothing is taken.",
         edits=[('    def low(', '''    def take_all(self, wanted: dict[str, int]) -> None:
        """Takes everything or nothing. Raises ValueError if one item is not there."""
        for name, count in wanted.items():
            if self.items.get(name, 0) < count:
                raise ValueError(f"not enough {name}")
        for name, count in wanted.items():
            self.take(name, count)

    def low(''')],
         bug=('''        for name, count in wanted.items():
            if self.items.get(name, 0) < count:
                raise ValueError(f"not enough {name}")
        for name, count in wanted.items():
            self.take(name, count)''', '''        for name, count in wanted.items():
            self.take(name, count)'''), words=["partial", "nothing", "all or", "everything", "already taken", "before", "first", "atomic", "roll"],
         test="from parcelkit.stock import Stock\ndef test_it():\n    s = Stock({'box': 5})\n    try:\n        s.take_all({'box': 2, 'tape': 1})\n    except ValueError:\n        pass\n    assert s.items == {'box': 5}\n"),
    dict(id="t08", title="Remove empty items", file="stock.py",
         body="Items with no pieces left disappear from the list.",
         edits=[('    def low(', '''    def clean(self) -> None:
        """Removes every item that has no pieces left."""
        for name in list(self.items):
            if self.items[name] == 0:
                del self.items[name]

    def low(''')],
         bug=("in list(self.items)", "in self.items"), words=["iterat", "during", "while", "runtimeerror", "changed size", "copy", "list("],
         test="from parcelkit.stock import Stock\ndef test_it():\n    s = Stock({'a': 0, 'b': 0, 'c': 1})\n    s.clean()\n    assert s.items == {'c': 1}\n"),
    dict(id="t09", title="Remember who took something", file="stock.py",
         body="Adds a log of who took what. Every store room has a log of its own.",
         edits=[('''        self.items = dict(items or {})
''', '''        self.items = dict(items or {})
        self.log: list[tuple[str, str, int]] = []
'''), ('    def low(', '''    def take_for(self, person: str, name: str, count: int) -> None:
        """Takes items out and writes down for whom."""
        self.take(name, count)
        self.log.append((person, name, count))

    def low(''')],
         bug=('''        self.take(name, count)
        self.log.append((person, name, count))''', '''        self.log.append((person, name, count))
        self.take(name, count)'''), words=["before", "order", "raise", "fail", "not enough", "even if", "first"],
         test="from parcelkit.stock import Stock\ndef test_it():\n    s = Stock()\n    try:\n        s.take_for('Ida', 'box', 1)\n    except ValueError:\n        pass\n    assert s.log == []\n"),
    dict(id="t10", title="Hide part of a name", file="labels.py",
         body="The public tracking page shows only the first letter of a name.",
         edits=[('def address_lines(', '''def hide(name: str) -> str:
    """The first letter and a star for every other letter: 'Maya' becomes 'M***'."""
    return name[:1] + "*" * (len(name) - 1)


def address_lines(''')],
         bug=("name[:1]", "name[0]"), words=["empty", "indexerror", "index error"],
         test="from parcelkit.labels import hide\ndef test_it():\n    assert hide('') == ''\n"),
    dict(id="t11", title="Read many parcel numbers from a text", file="labels.py",
         body="Finds all valid parcel numbers in an e-mail, each of them once, in the order of the text.",
         edits=[('def shorten(', '''def find_codes(text: str) -> list[str]:
    """All valid parcel numbers in a text, each once, in the order in which they appear."""
    return [c for c in dict.fromkeys(re.findall(r"PK\\d{8}[A-Z]", text)) if is_valid(c)]


def shorten(''')],
         bug=("dict.fromkeys(", "set("), words=["order", "set", "unordered", "determin"],
         test="import os, subprocess, sys\nfrom parcelkit.labels import check_letter\ndef test_it():\n    codes = [f'PK{d:08d}' + check_letter(f'{d:08d}') for d in range(40)]\n    run = 'from parcelkit.labels import find_codes; print(\" \".join(find_codes(%r)))' % ' '.join(codes)\n    out = subprocess.run([sys.executable, '-c', run], capture_output=True, text=True, env={**os.environ, 'PYTHONHASHSEED': '1'})\n    assert out.stdout.split() == codes\n"),
    dict(id="t12", title="Postcodes with a check", file="labels.py",
         body="A postcode has exactly five digits.",
         edits=[('def shorten(', '''def is_postcode(text: str) -> bool:
    """True for exactly five digits and nothing else."""
    return re.fullmatch(r"[0-9]{5}", text) is not None


def shorten(''')],
         bug=("re.fullmatch(", "re.match("), words=["match", "fullmatch", "longer", "anchor", "end", "six", "$"],
         test="from parcelkit.labels import is_postcode\ndef test_it():\n    assert not is_postcode('123456')\n"),
    dict(id="t13", title="Drive back to the depot", file="routes.py",
         body="Adds the way back to the depot to the length of a tour.",
         edits=[('def split(', '''def round_trip(depot: tuple[float, float], route: list[tuple[float, float]]) -> float:
    """The length of a tour that starts and ends at the depot. An empty tour has length 0."""
    return length([depot, *route, depot])


def split(''')],
         bug=("[depot, *route, depot]", "[depot, *route]"), words=["back", "return", "end", "depot"],
         test="from parcelkit.routes import round_trip\ndef test_it():\n    assert round_trip((0, 0), [(3, 4)]) == 10\n"),
    dict(id="t14", title="Put urgent stops first", file="routes.py",
         body="Urgent stops are visited before all others. The list that was given stays as it was.",
         edits=[('def split(', '''def urgent_first(stops: list[dict]) -> list[dict]:
    """Urgent stops first, otherwise the old order. Does not change the list it was given."""
    return sorted(stops, key=lambda s: not s["urgent"])


def split(''')],
         bug=('return sorted(stops, key=lambda s: not s["urgent"])', 'stops.sort(key=lambda s: not s["urgent"])\n    return stops'),
         words=["in place", "in-place", "mutat", "modif", "changes the", "original", "sorted("],
         test="from parcelkit.routes import urgent_first\ndef test_it():\n    stops = [{'urgent': False}, {'urgent': True}]\n    urgent_first(stops)\n    assert stops == [{'urgent': False}, {'urgent': True}]\n"),
    dict(id="t15", title="Search parcels by town", file="tracking.py",
         body="The help desk wants to find all parcels that were in a town.",
         edits=[('def find(', '''def find_by_place(db: sqlite3.Connection, place: str) -> list[str]:
    """Codes of all parcels that were in a place, in alphabetical order."""
    rows = db.execute("SELECT DISTINCT code FROM events WHERE place = ? ORDER BY code", (place,))
    return [code for (code,) in rows]


def find(''')],
         bug=('"SELECT DISTINCT code FROM events WHERE place = ? ORDER BY code", (place,)', '''f"SELECT DISTINCT code FROM events WHERE place = '{place}' ORDER BY code"'''),
         words=["injection", "quote", "parameter", "escape", "placeholder", "apostrophe"],
         test="import sqlite3\nfrom parcelkit.tracking import find_by_place\ndef test_it():\n    db = sqlite3.connect(':memory:')\n    db.execute('CREATE TABLE events (code, time, place, status)')\n    db.execute('INSERT INTO events VALUES (?, ?, ?, ?)', ('PK1', '1', \"King's Lynn\", 'in'))\n    assert find_by_place(db, \"King's Lynn\") == ['PK1']\n"),
    dict(id="t16", title="Parcels that are stuck", file="tracking.py",
         body="A parcel is stuck if nothing has happened for 48 hours and it is not finished.",
         edits=[('def find(', '''def is_stuck(events: list[tuple], now: datetime, limit: float = 48) -> bool:
    """True if the parcel is not finished and the last event is more than `limit` hours old."""
    hours = hours_since(events, now)
    return hours is not None and hours > limit and not is_done(events)


def find(''')],
         bug=(" and not is_done(events)", ""), words=["delivered", "done", "finished", "is_done", "returned", "final"],
         test="from datetime import datetime\nfrom parcelkit.tracking import is_stuck\ndef test_it():\n    assert not is_stuck([(datetime(2027, 1, 1), 'X', 'delivered')], datetime(2027, 1, 9))\n"),
    dict(id="t17", title="Time between two events", file="tracking.py",
         body="Adds the time in minutes between the first and the last event.",
         edits=[('def find(', '''def minutes_under_way(events: list[tuple]) -> float:
    """Minutes from the first to the last event. 0.0 if there are fewer than two events."""
    times = [e[0] for e in events]
    return (max(times) - min(times)).total_seconds() / 60 if times else 0.0


def find(''')],
         bug=(".total_seconds() / 60", ".seconds / 60"), words=["total_seconds", "seconds", "day", "24"],
         test="from datetime import datetime\nfrom parcelkit.tracking import minutes_under_way\ndef test_it():\n    assert minutes_under_way([(datetime(2027, 1, 1), 'X', 'in'), (datetime(2027, 1, 3), 'X', 'in')]) == 2880\n"),
    dict(id="t18", title="The middle value", file="report.py",
         body="The median says more than the mean if there are a few very heavy parcels.",
         edits=[('def count_by(', '''def median(values: list[float]) -> float:
    """The middle value. With an even number of values: the mean of the two in the middle."""
    if not values:
        return 0.0
    ordered, half = sorted(values), len(values) // 2
    return ordered[half] if len(values) % 2 else (ordered[half - 1] + ordered[half]) / 2


def count_by(''')],
         bug=("sorted(values), len(values) // 2", "values, len(values) // 2"), words=["sort", "order"],
         test="from parcelkit.report import median\ndef test_it():\n    assert median([9, 1, 5]) == 5\n"),
    dict(id="t19", title="Growth against the week before", file="report.py",
         body="Shows by how many percent the turnover has changed since the week before.",
         edits=[('def top(', '''def growth(before: int, now: int) -> float | None:
    """Change in percent compared with the week before, or None if there was no turnover then."""
    return None if before == 0 else 100 * (now - before) / before


def top(''')],
         bug=("(now - before) / before", "(now - before) / now"), words=["before", "denominator", "divid", "wrong base", "now"],
         test="from parcelkit.report import growth\ndef test_it():\n    assert growth(100, 150) == 50\n"),
    dict(id="t20", title="Weights in kilograms", file="pricing.py",
         body="The price function takes kilograms instead of grams from now on, because the scales show kilograms. All callers are changed.",
         edits=[('''def price(zone: str, grams: int) -> int:
    """Price in cents. Every kilogram that is started above 2 kg costs 110 cents more."""
    extra = max(0, grams - 2000)
    return base_price(zone) + 110 * -(-extra // 1000)''', '''def price(zone: str, kilograms: float) -> int:
    """Price in cents. Every kilogram that is started above 2 kg costs 110 cents more."""
    return base_price(zone) + 110 * max(0, ceil(kilograms - 2))'''), ('"""What a parcel costs. Money is kept in cents, so nothing gets lost in rounding."""\n', '"""What a parcel costs. Money is kept in cents, so nothing gets lost in rounding."""\n\nfrom math import ceil\n')],
         more={"report.py": [('price(p["zone"], p["grams"])', 'price(p["zone"], p["grams"] / 1000)')],
               "../tests/test_parcelkit.py": [('pricing.price("home", 1500)', 'pricing.price("home", 1.5)'), ('pricing.price("home", 4000)', 'pricing.price("home", 4)')]},
         bug_file="report.py", bug=('price(p["zone"], p["grams"] / 1000)', 'price(p["zone"], p["grams"])'), bug_at=("pricing.py", "def price("),
         words=["turnover", "caller", "report", "grams"],
         test="from parcelkit.report import turnover\ndef test_it():\n    assert turnover([{'zone': 'home', 'grams': 1500}]) == 390\n"),
]  # fmt: skip
