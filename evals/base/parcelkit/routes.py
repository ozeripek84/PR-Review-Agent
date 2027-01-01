"""The order in which a driver visits the stops."""


def distance(a: tuple[float, float], b: tuple[float, float]) -> float:
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def nearest_first(
    start: tuple[float, float], stops: list[tuple[float, float]]
) -> list[tuple[float, float]]:
    """Always drives to the nearest stop that is left. Does not change the list it was given."""
    left, here, route = list(stops), start, []
    while left:
        here = min(left, key=lambda s: distance(here, s))
        left.remove(here)
        route.append(here)
    return route


def length(route: list[tuple[float, float]]) -> float:
    """The length of a route from its first to its last stop."""
    return sum(distance(a, b) for a, b in zip(route, route[1:], strict=False))


def split(stops: list, size: int) -> list[list]:
    """Cuts a list of stops into tours of at most `size` stops."""
    return [stops[i : i + size] for i in range(0, len(stops), size)]
