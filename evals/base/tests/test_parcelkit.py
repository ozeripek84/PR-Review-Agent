from datetime import date

from parcelkit import dates, labels, pricing, report, routes
from parcelkit.stock import Stock


def test_price():
    assert pricing.price("home", 1500) == 390
    assert pricing.price("home", 4000) == 610


def test_working_days():
    assert dates.add_working_days(date(2027, 1, 4), 2) == date(2027, 1, 6)


def test_labels():
    assert labels.shorten("short") == "short"


def test_route():
    assert routes.nearest_first((0, 0), [(5, 0), (1, 0)]) == [(1, 0), (5, 0)]


def test_report():
    assert report.count_by([{"zone": "home"}, {"zone": "home"}], "zone") == {"home": 2}


def test_stock():
    stock = Stock({"box": 5})
    stock.take("box", 2)
    assert stock.items == {"box": 3}
