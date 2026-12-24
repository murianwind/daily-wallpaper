"""Edge strength of a picture: how much fine detail each part has."""

from PIL import Image, ImageFilter, ImageStat

from .config import EDGE_BLUR_RADIUS


def edge_map(image: Image.Image) -> Image.Image:
    """Edge strength per pixel of a grayscale image, without the outermost pixel ring.

    Pillow fills that ring of FIND_EDGES output with copies of the source pixels, which would read
    as detail even in a flat picture. The map is therefore 1 pixel smaller on every side.
    """
    edges = image.filter(ImageFilter.GaussianBlur(EDGE_BLUR_RADIUS))
    edges = edges.filter(ImageFilter.FIND_EDGES)
    return edges.crop((1, 1, edges.width - 1, edges.height - 1))


def mean_detail(edges: Image.Image, box: tuple[int, int, int, int]) -> float:
    """Mean edge strength inside a box given in the coordinates of the original image."""
    left, top, right, bottom = box
    return ImageStat.Stat(edges.crop((left - 1, top - 1, right - 1, bottom - 1))).mean[0]
