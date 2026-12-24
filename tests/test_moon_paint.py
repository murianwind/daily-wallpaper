import random

from PIL import Image, ImageChops
from pytest_bdd import given, parsers, scenarios, then, when

from support import capture
from wallpaper import config, moon_painter

scenarios("features/moon_paint.feature")

SKY_LEVEL = 30
BRIGHT = 200
DARK = 110
DENSE_CLOUD = 150
THIN_CLOUD = 70
GRAIN = 12


@given("어두운 단색 캔버스", target_fixture="canvas")
def _canvas():
    return Image.new("L", (config.WALLPAPER_WIDTH, config.WALLPAPER_HEIGHT), SKY_LEVEL)


def _cloud_over_right_half(level):
    canvas = Image.new("L", (config.WALLPAPER_WIDTH, config.WALLPAPER_HEIGHT), SKY_LEVEL)
    x, y = _center(canvas, "right")
    reach = 3 * _radius(canvas)
    canvas.paste(level, (x, y - reach, x + reach, y + reach))
    return canvas


@given("달 자리 오른쪽 절반을 짙은 구름이 덮은 캔버스", target_fixture="canvas")
def _dense_cloud():
    return _cloud_over_right_half(DENSE_CLOUD)


@given("달 자리 오른쪽 절반을 옅은 구름이 덮은 캔버스", target_fixture="canvas")
def _thin_cloud():
    return _cloud_over_right_half(THIN_CLOUD)


@given("달 자리의 85% 를 짙은 구름이 덮은 캔버스", target_fixture="canvas")
def _mostly_covered():
    canvas = Image.new("L", (config.WALLPAPER_WIDTH, config.WALLPAPER_HEIGHT), SKY_LEVEL)
    x, y = _center(canvas, "right")
    radius = _radius(canvas)
    canvas.paste(
        DENSE_CLOUD, (x - round(0.7 * radius), y - 3 * radius, x + 3 * radius, y + 3 * radius)
    )
    return canvas


@given("종이 결이 있는 어두운 하늘 캔버스", target_fixture="canvas")
def _grainy_sky():
    rng = random.Random(1)
    size = (config.WALLPAPER_WIDTH, config.WALLPAPER_HEIGHT)
    canvas = Image.new("L", size)
    canvas.putdata([SKY_LEVEL + rng.randint(-GRAIN, GRAIN) for _ in range(size[0] * size[1])])
    return canvas


SIDE_X_RATIOS = {"left": 0.25, "right": 0.75}
SPOT_Y_RATIO = 0.25


def _center(canvas, side):
    return (round(canvas.width * SIDE_X_RATIOS[side]), round(canvas.height * SPOT_Y_RATIO))


def _radius(canvas):
    return round(canvas.width * config.MOON_RADIUS_RATIO)


@when(parsers.parse("{side} 쪽에 {phase} 달을 그린다"), target_fixture="painted")
def _paint(canvas, ctx, side, phase):
    ctx["side"] = side
    before = canvas.copy()
    moon = moon_painter.Moon(phase=phase, side=side)
    moon_painter.paint_moon(canvas, moon, _center(canvas, side))
    return before


@when(parsers.parse("{side} 쪽에 {phase} 달을 그리려 한다"))
def _try_paint(canvas, ctx, side, phase):
    moon = moon_painter.Moon(phase=phase, side=side)
    _, ctx["error"] = capture(moon_painter.paint_moon, canvas, moon, _center(canvas, side))


@then("달 중심 픽셀은 밝다")
def _center_bright(canvas, ctx):
    assert canvas.getpixel(_center(canvas, ctx["side"])) > BRIGHT


@then("화면 가운데 같은 높이의 픽셀은 어둡다")
def _screen_center_dark(canvas):
    assert canvas.getpixel((canvas.width // 2, _center(canvas, "left")[1])) < DARK


@then("반대쪽 같은 높이의 픽셀은 어둡다")
def _opposite_dark(canvas, ctx):
    other = "left" if ctx["side"] == "right" else "right"
    assert canvas.getpixel(_center(canvas, other)) < DARK


def _sample(canvas, ctx, offset_ratio, direction):
    x, y = _center(canvas, ctx["side"])
    return canvas.getpixel((x + direction * round(_radius(canvas) * offset_ratio), y))


def _check(level, state):
    assert (level > BRIGHT) if state == "밝다" else (level < DARK)


@then(parsers.parse("달 중심에서 오른쪽으로 {ratio:f} 반지름 지점은 {state}"))
def _right_sample(canvas, ctx, ratio, state):
    _check(_sample(canvas, ctx, ratio, +1), state)


@then(parsers.parse("달 중심에서 왼쪽으로 {ratio:f} 반지름 지점은 {state}"))
def _left_sample(canvas, ctx, ratio, state):
    _check(_sample(canvas, ctx, ratio, -1), state)


@then(parsers.parse("달 중심에서 오른쪽으로 {ratio:f} 반지름 지점은 구름 밝기 그대로이다"))
def _right_is_cloud(canvas, ctx, ratio):
    assert abs(_sample(canvas, ctx, ratio, +1) - DENSE_CLOUD) <= 2


@then(parsers.parse("달 중심에서 왼쪽으로 {ratio:f} 반지름 지점은 구름 밝기 그대로이다"))
def _left_is_cloud(canvas, ctx, ratio):
    assert abs(_sample(canvas, ctx, ratio, -1) - DENSE_CLOUD) <= 2


@then(parsers.parse("달 중심에서 오른쪽으로 {ratio:f} 반지름 지점은 구름과 달 사이의 밝기이다"))
def _right_is_between(canvas, ctx, ratio):
    halfway = (THIN_CLOUD + config.MOON_LEVEL) / 2  # the thin cloud is half the fade range
    assert abs(_sample(canvas, ctx, ratio, +1) - halfway) <= 8


@then("구름 안쪽 달 둘레의 픽셀은 구름 밝기 그대로이다")
def _halo_hidden(canvas, ctx):
    x, y = _center(canvas, ctx["side"])
    assert abs(canvas.getpixel((x + round(_radius(canvas) * 1.5), y)) - DENSE_CLOUD) <= 2


@then("달 안쪽 밝기의 편차는 하늘 결의 편차를 넘지 않는다")
def _moon_is_not_blotchy(canvas, ctx):
    x, y = _center(canvas, ctx["side"])
    inner = round(_radius(canvas) * 0.5)
    low, high = canvas.crop((x - inner, y - inner, x + inner, y + inner)).getextrema()
    assert high - low <= 2 * GRAIN


@then("캔버스는 바뀌지 않았다")
def _unchanged(canvas, painted):
    assert ImageChops.difference(canvas, painted).getbbox() is None


@then("달 입력 오류가 발생한다")
def _error(ctx):
    assert isinstance(ctx["error"], ValueError)
