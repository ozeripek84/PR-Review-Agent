"""Boxes and labels in the store room."""


class Stock:
    def __init__(self, items: dict[str, int] | None = None) -> None:
        self.items = dict(items or {})

    def add(self, name: str, count: int) -> None:
        if count <= 0:
            raise ValueError("count must be positive")
        self.items[name] = self.items.get(name, 0) + count

    def take(self, name: str, count: int) -> None:
        """Takes items out. Raises ValueError if there are not enough."""
        if self.items.get(name, 0) < count:
            raise ValueError(f"not enough {name}")
        self.items[name] -= count

    def low(self, limit: int = 10) -> list[str]:
        """Names of everything with fewer than `limit` pieces, in alphabetical order."""
        return sorted(n for n, c in self.items.items() if c < limit)
