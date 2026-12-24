"""Pick where to paint the moon: a calm patch of the sky the model painted."""

import logging
import statistics

from PIL import ImageStat

from .config import (
    MOON_MAX_DETAIL,
    MOON_MIN_BRIGHTNESS_RATIO,
    MOON_RADIUS_RATIO,
    MOON_SPOT_X_RATIOS,
    MOON_SPOT_Y_RATIOS,
    MOON_WINDOW_RADIUS_RATIO,
    SKY_SIDES,
)
from .edges import edge_map, mean_detail

logger = logging.getLogger(__name__)


def find_spot(canvas, side: str) -> tuple[int, int] | None:
    """Center for the moon, or None when no calm spot exists.

    A spot is calm when little detail lies around it and it is not clearly darker than the sky
    (a flat dark silhouette has no detail either, but it is not sky; the sky's brightness is the
    median of the brighter half of the candidates, so one patch of fog does not set it). The
    preferred side is tried first, then the other one. On each side the calm spot with the least
    detail wins (it is not a ranking of the candidates: the config order only breaks exact ties).
    The choice, or the lack of one, is logged with the detail that decided it.
    """
    if side not in SKY_SIDES:
        raise ValueError(f"unknown moon side: {side!r}")
    edges = edge_map(canvas)
    half = round(canvas.width * MOON_RADIUS_RATIO * MOON_WINDOW_RADIUS_RATIO)
    other = next(candidate for candidate in SKY_SIDES if candidate != side)
    spots = {current: _candidate_spots(canvas, current) for current in (side, other)}
    brightness = {
        spot: _mean_around(canvas, spot, half)
        for side_spots in spots.values()
        for spot in side_spots
    }
    floor = _sky_brightness(brightness.values()) * MOON_MIN_BRIGHTNESS_RATIO
    dark = sum(1 for level in brightness.values() if level < floor)
    logger.info("brightness floor=%.0f dark spots=%d", floor, dark)
    least = float("inf")
    for current in (side, other):
        lit = [spot for spot in spots[current] if brightness[spot] >= floor]
        if not lit:
            continue
        details = [_detail_around(edges, spot, half) for spot in lit]
        best = min(range(len(lit)), key=details.__getitem__)  # first of equals wins
        if details[best] <= MOON_MAX_DETAIL:
            logger.info("moon spot=%s side=%s detail=%.2f", lit[best], current, details[best])
            return lit[best]
        least = min(least, details[best])
    logger.info("no calm spot for the moon (least detail=%.2f)", least)
    return None


def _sky_brightness(levels) -> float:
    brighter_half = sorted(levels, reverse=True)[: max(1, len(levels) // 2)]
    return statistics.median(brighter_half)


def _candidate_spots(canvas, side: str) -> list[tuple[int, int]]:
    return [
        (round(canvas.width * x), round(canvas.height * y))
        for x in MOON_SPOT_X_RATIOS[side]
        for y in MOON_SPOT_Y_RATIOS
    ]


def _window(center: tuple[int, int], half: int) -> tuple[int, int, int, int]:
    x, y = center
    return (x - half, y - half, x + half, y + half)


def _mean_around(canvas, center: tuple[int, int], half: int) -> float:
    return ImageStat.Stat(canvas.crop(_window(center, half))).mean[0]


def _detail_around(edges, center: tuple[int, int], half: int) -> float:
    return mean_detail(edges, _window(center, half))
