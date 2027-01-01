"""Numbers for the weekly report."""

from parcelkit.pricing import price


def average(values: list[float]) -> float:
    """The mean, or 0.0 for an empty list."""
    return sum(values) / len(values) if values else 0.0


def count_by(rows: list[dict], key: str) -> dict:
    """How many rows there are for each value of `key`."""
    counts: dict = {}
    for row in rows:
        counts[row[key]] = counts.get(row[key], 0) + 1
    return counts


def turnover(parcels: list[dict]) -> int:
    """What all parcels together cost, in cents. A parcel has a zone and a weight in grams."""
    return sum(price(p["zone"], p["grams"]) for p in parcels)


def top(counts: dict, n: int = 3) -> list[tuple]:
    """The n largest counts, largest first. The same count is sorted by name."""
    return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:n]
