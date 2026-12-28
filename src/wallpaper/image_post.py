"""Turn the raw generated image into an iPhone-sized grayscale JPEG.

The whole painting (sky included) comes from the model. It is trimmed and fitted to the screen, its
top part is dimmed so the clock and icons stay readable in white, and if it is too bright (so iOS
would show dark text) its tones are compressed to a dark range, keeping detail. Rain or snow is
painted over it, then the moon in a calm patch of its sky (none if the sky is busy), so the
darkening does not dim them.
"""

import io

from PIL import Image, ImageChops, ImageStat, UnidentifiedImageError

from .config import (
    EDGE_TRIM_RATIO,
    MAX_MEAN_BRIGHTNESS,
    MIN_BLACK_LEVEL,
    TOP_DIM_BAND_RATIO,
    TOP_DIM_RATIO,
)
from .moon_painter import Moon, paint_moon
from .moon_spot import find_spot
from .precipitation import Precipitation, paint_precipitation

JPEG_QUALITY = 92
_OPAQUE = 255


class ImageProcessingError(RuntimeError):
    """The generated data could not be read as an image."""


def open_gray(raw: bytes) -> Image.Image:
    """Decode generated image bytes into an 8-bit grayscale image."""
    try:
        with Image.open(io.BytesIO(raw)) as source:
            return source.convert("L")
    except (UnidentifiedImageError, OSError) as exc:
        raise ImageProcessingError("generated data is not a valid image") from exc


def open_trimmed(raw: bytes) -> Image.Image:
    """The part of a generated picture that ends up on screen: gray, with its edges trimmed off."""
    return _trim_edges(open_gray(raw))


def to_wallpaper(
    raw: bytes,
    width: int,
    height: int,
    moon: Moon | None = None,
    precipitation: Precipitation | None = None,
) -> bytes:
    fitted = _dim_top(_cover_fit(open_trimmed(raw), width, height))
    # The moon's spot is judged before the tones are compressed: compression shrinks contrast by a
    # factor that depends on how bright the picture is, and a bright picture must not make a cliff
    # look calm.
    spot = find_spot(fitted, moon.side) if moon is not None else None
    canvas = _compress_tones(fitted)
    if precipitation is not None:
        paint_precipitation(canvas, precipitation)
    if moon is not None and spot is not None:
        paint_moon(canvas, moon, spot, clouds_in=fitted)

    # Saved as 3-channel JPEG (neutral chroma costs almost nothing) for maximum iOS compatibility.
    output = io.BytesIO()
    canvas.convert("RGB").save(output, format="JPEG", quality=JPEG_QUALITY, optimize=True)
    return output.getvalue()


def _trim_edges(image: Image.Image) -> Image.Image:
    margin_x, margin_y = round(image.width * EDGE_TRIM_RATIO), round(image.height * EDGE_TRIM_RATIO)
    return image.crop((margin_x, margin_y, image.width - margin_x, image.height - margin_y))


def _cover_fit(image: Image.Image, width: int, height: int) -> Image.Image:
    scale = max(width / image.width, height / image.height)
    resized = image.resize(
        (max(width, round(image.width * scale)), max(height, round(image.height * scale))),
        Image.Resampling.LANCZOS,
    )
    left = (resized.width - width) // 2
    top = (resized.height - height) // 2
    return resized.crop((left, top, left + width, top + height))


def _compress_tones(image: Image.Image) -> Image.Image:
    """Map black..white linearly onto MIN_BLACK_LEVEL..(a level that gives the mean ceiling).

    Unlike a gamma curve this keeps the shadows apart instead of crushing them to black.
    """
    mean = ImageStat.Stat(image).mean[0]
    if mean <= MAX_MEAN_BRIGHTNESS:
        return image
    scale = (MAX_MEAN_BRIGHTNESS - MIN_BLACK_LEVEL) / mean
    return image.point([round(MIN_BLACK_LEVEL + scale * level) for level in range(256)])


def _dim_top(image: Image.Image) -> Image.Image:
    """Darken the top band: TOP_DIM_RATIO of the brightness at the top edge, none at its end."""
    band = round(image.height * TOP_DIM_BAND_RATIO)
    ramp = Image.linear_gradient("L").resize((image.width, band))
    dimming = ramp.point(
        lambda v: round(_OPAQUE * (TOP_DIM_RATIO + (1 - TOP_DIM_RATIO) * v / _OPAQUE))
    )
    dimmed = image.copy()
    dimmed.paste(ImageChops.multiply(image.crop((0, 0, image.width, band)), dimming), (0, 0))
    return dimmed
