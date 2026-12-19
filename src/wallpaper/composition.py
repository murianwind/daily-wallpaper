"""Judge whether a generated painting keeps its detail in the middle of the frame.

The lock screen puts the clock on top and widgets at the bottom, and the home screen puts icons on
top and the dock at the bottom, so the subject should sit in the middle band with calm sky above and
calm mist or water below. The score compares edge density outside that band with the density in it.
"""

from PIL import Image, ImageFilter, ImageStat

from .config import (
    COMPOSITION_BLUR_RADIUS,
    COMPOSITION_BOTTOM_START,
    COMPOSITION_MIDDLE,
    COMPOSITION_TOP_END,
    MIN_MIDDLE_DETAIL,
)
from .image_post import open_gray


def imbalance(raw: bytes) -> float:
    """Detail of the busier outer band (top or bottom) relative to the middle band."""
    edges = _edge_map(open_gray(raw))
    outer = max(
        _detail(edges, 0.0, COMPOSITION_TOP_END), _detail(edges, COMPOSITION_BOTTOM_START, 1.0)
    )
    return outer / max(_detail(edges, *COMPOSITION_MIDDLE), MIN_MIDDLE_DETAIL)


def _edge_map(image: Image.Image) -> Image.Image:
    """Edge strength per pixel, without the outermost pixel ring.

    Pillow fills that ring of FIND_EDGES output with copies of the source pixels, which would read
    as detail even in a flat picture.
    """
    edges = image.filter(ImageFilter.GaussianBlur(COMPOSITION_BLUR_RADIUS))
    edges = edges.filter(ImageFilter.FIND_EDGES)
    return edges.crop((1, 1, edges.width - 1, edges.height - 1))


def _detail(edges: Image.Image, start: float, end: float) -> float:
    band = edges.crop((0, round(edges.height * start), edges.width, round(edges.height * end)))
    return ImageStat.Stat(band).mean[0]
