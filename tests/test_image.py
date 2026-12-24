import io

from PIL import Image, ImageChops, ImageDraw, ImageStat
from pytest_bdd import given, parsers, scenarios, then, when

from support import capture, png_bytes
from wallpaper import config, image_post, moon_painter

scenarios("features/image.feature")

BROWN = (70, 50, 30)
GREEN = (0, 80, 0)
DARK_GRAY = 40
GEN_SIZE = (768, 1664)


def _encode(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


@given(parsers.parse("{width:d}x{height:d} PNG 이미지"), target_fixture="raw")
def _plain(width, height):
    return png_bytes(width, height)


@given("가로 3등분(빨강, 초록, 파랑)된 1200x400 PNG 이미지", target_fixture="raw")
def _three_bands():
    image = Image.new("RGB", (1200, 400))
    for index, color in enumerate([(90, 0, 0), GREEN, (0, 0, 90)]):
        image.paste(color, (index * 400, 0, (index + 1) * 400, 400))
    return _encode(image)


@given("갈색 단색 PNG 이미지", target_fixture="raw")
def _brown():
    return png_bytes(300, 600, color=BROWN)


@given("사방에 6% 두께의 흰 테두리가 있는 검은색 880x1920 PNG 이미지", target_fixture="raw")
def _framed():
    width, height = 880, 1920
    image = Image.new("L", (width, height), 255)
    margin_x, margin_y = round(width * 0.06), round(height * 0.06)
    image.paste(0, (margin_x, margin_y, width - margin_x, height - margin_y))
    return _encode(image)


@given("왼쪽은 검은색 오른쪽은 흰색인 768x1664 PNG 이미지", target_fixture="raw")
def _half_black_half_white():
    image = Image.new("L", GEN_SIZE, 255)
    image.paste(0, (0, 0, GEN_SIZE[0] // 2, GEN_SIZE[1]))
    return _encode(image)


@given("밝은 회색 단색 768x1664 PNG 이미지", target_fixture="raw")
def _bright_gray():
    return png_bytes(*GEN_SIZE, color=190, mode="L")


@given("어두운 회색 단색 768x1664 PNG 이미지", target_fixture="raw")
def _dark_gray():
    return png_bytes(*GEN_SIZE, color=DARK_GRAY, mode="L")


def _cliff_picture(x_range, sky=140, cliff=30):
    """A flat grey picture with bars over the upper part of the given width range."""
    image = Image.new("L", GEN_SIZE, sky)
    draw = ImageDraw.Draw(image)
    top, bottom = round(GEN_SIZE[1] * 0.05), round(GEN_SIZE[1] * 0.40)
    for x in range(round(GEN_SIZE[0] * x_range[0]), round(GEN_SIZE[0] * x_range[1]), 20):
        draw.rectangle((x, top, x + 9, bottom), fill=cliff)
    return _encode(image)


@given("오른쪽 위쪽에 절벽이 있는 768x1664 PNG 이미지", target_fixture="raw")
def _cliff_on_right():
    return _cliff_picture((0.5, 1.0))


@given("오른쪽 위쪽에 대비가 낮은 절벽이 있는 밝은 768x1664 PNG 이미지", target_fixture="raw")
def _faint_cliff_on_right():
    return _cliff_picture((0.5, 1.0), sky=240, cliff=120)


@given("오른쪽 위에 짙은 구름이 걸친 밝은 768x1664 PNG 이미지", target_fixture="raw")
def _dense_cloud_on_bright_picture():
    image = Image.new("L", GEN_SIZE, 170)
    left = round(GEN_SIZE[0] * 0.65)
    box = (left, round(GEN_SIZE[1] * 0.10), round(GEN_SIZE[0] * 0.76), round(GEN_SIZE[1] * 0.40))
    ImageDraw.Draw(image).rectangle(box, fill=245)
    return _encode(image)


@given("위쪽 전체에 절벽이 있는 768x1664 PNG 이미지", target_fixture="raw")
def _cliff_across_top():
    return _cliff_picture((0.0, 1.0))


@given("투명 배경 RGBA PNG 이미지", target_fixture="raw")
def _transparent():
    return png_bytes(300, 600, color=(10, 20, 30, 0), mode="RGBA")


@given("이미지가 아닌 바이트", target_fixture="raw")
def _not_an_image():
    return b"definitely not an image"


@when(parsers.parse("{width:d}x{height:d} 크기로 변환한다"))
def _convert(raw, ctx, width, height):
    ctx["result"], ctx["error"] = capture(image_post.to_wallpaper, raw, width, height)


@when(parsers.parse("{width:d}x{height:d} 크기로 {side} 쪽 {phase} 달과 함께 변환한다"))
def _convert_with_moon(raw, ctx, width, height, side, phase):
    moon = moon_painter.Moon(phase=phase, side=side)
    ctx["result"], ctx["error"] = capture(image_post.to_wallpaper, raw, width, height, moon)


@then(parsers.parse("결과는 {width:d}x{height:d} JPEG 이다"))
def _is_jpeg(ctx, width, height):
    assert ctx["error"] is None
    with Image.open(io.BytesIO(ctx["result"])) as image:
        assert image.format == "JPEG"
        assert image.size == (width, height)


def _luma(red, green, blue):
    """ITU-R BT.601 luma, the same weighting Pillow uses for RGB -> L."""
    return 0.299 * red + 0.587 * green + 0.114 * blue


def _pixel(ctx, x_ratio, y_ratio):
    with Image.open(io.BytesIO(ctx["result"])) as image:
        rgb = image.convert("RGB")
        return rgb.getpixel((int(rgb.width * x_ratio), int(rgb.height * y_ratio)))


def _gray(ctx, x_ratio, y_ratio):
    return _pixel(ctx, x_ratio, y_ratio)[0]


def _assert_gray_level(pixel, expected):
    assert max(pixel) - min(pixel) <= 2
    assert abs(pixel[0] - expected) <= 4


@then("결과의 가운데 픽셀은 초록색의 밝기이다")
def _center_is_green_level(ctx):
    _assert_gray_level(_pixel(ctx, 0.5, 0.5), _luma(*GREEN))


@then("결과의 가운데 픽셀은 갈색의 밝기이다")
def _center_is_brown_level(ctx):
    _assert_gray_level(_pixel(ctx, 0.5, 0.5), _luma(*BROWN))


@then("결과의 가운데 픽셀은 어두운 회색의 밝기이다")
def _center_is_dark_gray(ctx):
    _assert_gray_level(_pixel(ctx, 0.5, 0.5), DARK_GRAY)


@then("결과의 가장자리 표본 픽셀에는 테두리의 흰색이 없다")
def _edges_have_no_frame(ctx):
    for x_ratio in (0.0, 0.5, 0.999):
        for y_ratio in (0.0, 0.5, 0.999):
            assert _pixel(ctx, x_ratio, y_ratio)[0] < 60


@then("결과의 위 중간 아래 표본에서 오른쪽은 왼쪽보다 훨씬 밝다")
def _picture_fills_screen(ctx):
    for y_ratio in (0.1, 0.5, 0.98):
        assert _gray(ctx, 0.75, y_ratio) >= _gray(ctx, 0.25, y_ratio) + 50


@then("결과의 맨 위 픽셀은 어두운 띠 바로 아래 픽셀보다 어둡다")
def _top_is_darker(ctx):
    assert _gray(ctx, 0.5, 0.005) + 10 <= _gray(ctx, 0.5, config.TOP_DIM_BAND_RATIO + 0.01)


@then("결과의 어두운 띠 아래는 밝기가 일정하다")
def _below_band_is_even(ctx):
    levels = [_gray(ctx, 0.5, ratio) for ratio in (config.TOP_DIM_BAND_RATIO + 0.01, 0.6, 0.95)]
    assert max(levels) - min(levels) <= 3


@then("결과의 아래쪽 왼쪽 표본은 최소 검정 밝기 이상이다")
def _blacks_not_crushed(ctx):
    for y_ratio in (0.6, 0.8, 0.98):
        assert _gray(ctx, 0.25, y_ratio) >= config.MIN_BLACK_LEVEL - 2


def _mean(ctx):
    with Image.open(io.BytesIO(ctx["result"])) as image:
        return ImageStat.Stat(image.convert("L")).mean[0]


@then("결과 전체의 평균 밝기는 상한 이하이다")
def _mean_below_ceiling(ctx):
    assert _mean(ctx) <= config.MAX_MEAN_BRIGHTNESS + 2


@then("결과 전체의 평균 밝기는 상한 근처이다")
def _mean_near_ceiling(ctx):
    assert config.MAX_MEAN_BRIGHTNESS - 12 <= _mean(ctx) <= config.MAX_MEAN_BRIGHTNESS + 2


def _brightest(ctx, x_range, y_range):
    """Highest gray level inside the region given as (start, end) width and height ratios."""
    with Image.open(io.BytesIO(ctx["result"])) as image:
        gray = image.convert("L")
        box = (
            round(gray.width * x_range[0]),
            round(gray.height * y_range[0]),
            round(gray.width * x_range[1]),
            round(gray.height * y_range[1]),
        )
        return gray.crop(box).getextrema()[1]


# Well inside the cloud patch of the bright picture, in screen pixels (left, top, right, bottom).
_CLOUD_CORE = (830, 600, 940, 900)
SKY_ROWS = (0.10, 0.40)
LEFT_SKY = (0.10, 0.45)
RIGHT_SKY = (0.55, 0.90)


@then("결과의 오른쪽 위 하늘에는 달이 있다")
def _moon_in_right_sky(ctx):
    assert _brightest(ctx, RIGHT_SKY, SKY_ROWS) > 200


@then("결과의 왼쪽 위 하늘에는 달이 있다")
def _moon_in_left_sky(ctx):
    assert _brightest(ctx, LEFT_SKY, SKY_ROWS) > 200


@then("결과의 오른쪽 위 절벽에는 달이 얹히지 않았다")
def _no_moon_on_cliff(ctx):
    assert _brightest(ctx, RIGHT_SKY, SKY_ROWS) < 150


@then("결과의 위쪽 하늘에는 달이 없다")
def _no_moon_in_sky(ctx):
    assert _brightest(ctx, (0.0, 1.0), SKY_ROWS) < 150


@then("결과는 달 없이 변환한 결과와 같다")
def _same_as_without_moon(raw, ctx):
    assert ctx["result"] == image_post.to_wallpaper(raw, 1179, 2556)


@then("결과의 모든 표본 픽셀은 회색이다")
def _samples_are_gray(ctx):
    for x_ratio in (0.1, 0.5, 0.9):
        for y_ratio in (0.1, 0.5, 0.9):
            red, green, blue = _pixel(ctx, x_ratio, y_ratio)
            assert max(red, green, blue) - min(red, green, blue) <= 2


@then("이미지 처리 오류가 발생한다")
def _processing_error(ctx):
    assert isinstance(ctx["error"], image_post.ImageProcessingError)


@then("결과의 구름 안쪽 달 자리에는 달이 얹히지 않았다")
def _cloud_hides_moon(raw, ctx):
    cloud_only = image_post.to_wallpaper(raw, 1179, 2556)
    with (
        Image.open(io.BytesIO(ctx["result"])) as with_moon,
        Image.open(io.BytesIO(cloud_only)) as without_moon,
    ):
        difference = ImageChops.difference(
            with_moon.convert("L").crop(_CLOUD_CORE), without_moon.convert("L").crop(_CLOUD_CORE)
        )
    assert difference.getextrema()[1] <= 3
