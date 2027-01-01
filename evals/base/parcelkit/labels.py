"""Reading and writing what stands on a parcel."""

import re

CODE = re.compile(r"^PK(\d{8})([A-Z])$")


def check_letter(digits: str) -> str:
    """The last letter of a parcel number, so that a typing mistake is noticed."""
    total = sum((i + 1) * int(d) for i, d in enumerate(digits))
    return chr(ord("A") + total % 26)


def is_valid(code: str) -> bool:
    found = CODE.match(code)
    return bool(found) and check_letter(found[1]) == found[2]


def shorten(name: str, width: int = 20) -> str:
    """Cuts a long name so that the result, with its dots, fits into `width` letters."""
    return name if len(name) <= width else name[: width - 3] + "..."


def address_lines(name: str, street: str, town: str, postcode: str) -> list[str]:
    return [shorten(name, 30), street.strip(), f"{postcode} {town.upper()}"]
