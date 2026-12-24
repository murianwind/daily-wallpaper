"""Pick where to paint the moon: a calm patch of the sky the model painted."""

from .config import (
    MOON_MAX_DETAIL,
    MOON_RADIUS_RATIO,
    MOON_SPOT_X_RATIOS,
    MOON_SPOT_Y_RATIOS,
    MOON_WINDOW_RADIUS_RATIO,
    SKY_SIDES,
)
from .edges import edge_map, mean_detail


def find_spot(canvas, side: str) -> tuple[int, int] | None:
    """Center for the moon, or None when no calm spot exists.

    The preferred side is tried first, then the other one. On each side the spot with the least
    detail around it wins; ties go to the candidate listed first in the config.
    """
    if side not in SKY_SIDES:
        raise ValueError(f"unknown moon side: {side!r}")
    edges = edge_map(canvas)
    half = round(canvas.width * MOON_RADIUS_RATIO * MOON_WINDOW_RADIUS_RATIO)
    other = next(candidate for candidate in SKY_SIDES if candidate != side)
    for current in (side, other):
        spots = [
            (round(canvas.width * x), round(canvas.height * y))
            for x in MOON_SPOT_X_RATIOS[current]
            for y in MOON_SPOT_Y_RATIOS
        ]
        details = [_detail_around(edges, spot, half) for spot in spots]
        best = min(range(len(spots)), key=details.__getitem__)  # first of equals wins
        detail, spot = details[best], spots[best]
        if detail <= MOON_MAX_DETAIL:
            return spot
    return None


def _detail_around(edges, center: tuple[int, int], half: int) -> float:
    x, y = center
    return mean_detail(edges, (x - half, y - half, x + half, y + half))
