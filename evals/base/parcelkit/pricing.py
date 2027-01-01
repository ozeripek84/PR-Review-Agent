"""What a parcel costs. Money is kept in cents, so nothing gets lost in rounding."""

ZONES = {"home": 390, "near": 690, "far": 1290}


def base_price(zone: str) -> int:
    """Price in cents for a parcel of up to 2 kg."""
    return ZONES[zone]


def price(zone: str, grams: int) -> int:
    """Price in cents. Every kilogram that is started above 2 kg costs 110 cents more."""
    extra = max(0, grams - 2000)
    return base_price(zone) + 110 * -(-extra // 1000)


def discount(cents: int, percent: int) -> int:
    """The price after a discount, rounded to the nearest cent."""
    return round(cents * (100 - percent) / 100)
