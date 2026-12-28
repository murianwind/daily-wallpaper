"""Judge whether a generated painting keeps its detail in the middle of the frame.

The lock screen puts the clock on top and widgets at the bottom, and the home screen puts icons on
top and the dock at the bottom, so the subject should sit in the middle band with calm sky above and
calm mist or water below. The score compares edge density outside that band with the density in it,
on the part of the picture that reaches the screen: a paper border in the trimmed margin is not
counted.
"""

from PIL import Image, ImageStat

from .config import (
    COMPOSITION_BOTTOM_START,
    COMPOSITION_MIDDLE,
    COMPOSITION_TOP_END,
    MIN_MIDDLE_DETAIL,
)
from .edges import edge_map
from .image_post import open_trimmed


def imbalance(raw: bytes) -> float:
    """Detail of the busier outer band (top or bottom) relative to the middle band."""
    edges = edge_map(open_trimmed(raw))
    outer = max(
        _detail(edges, 0.0, COMPOSITION_TOP_END), _detail(edges, COMPOSITION_BOTTOM_START, 1.0)
    )
    return outer / max(_detail(edges, *COMPOSITION_MIDDLE), MIN_MIDDLE_DETAIL)


def _detail(edges: Image.Image, start: float, end: float) -> float:
    band = edges.crop((0, round(edges.height * start), edges.width, round(edges.height * end)))
    return ImageStat.Stat(band).mean[0]
