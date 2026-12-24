import logging
import re

from PIL import Image, ImageDraw
from pytest_bdd import given, parsers, scenarios, then, when

from support import capture
from wallpaper import config, moon_spot

scenarios("features/moon_spot.feature")

BASE = 100
BAR = 30
DARK = 40
FOG = 200
TOP_BAND = (0.05, 0.40)


def _flat():
    return Image.new("L", (config.WALLPAPER_WIDTH, config.WALLPAPER_HEIGHT), BASE)


def _bars(canvas, x_range, y_range, spacing=20):
    """Dark bars over the given (start, end) width and height ratios, standing in for a cliff."""
    draw = ImageDraw.Draw(canvas)
    left, right = (round(canvas.width * ratio) for ratio in x_range)
    top, bottom = (round(canvas.height * ratio) for ratio in y_range)
    for x in range(left, right, spacing):
        draw.rectangle((x, top, x + 9, bottom), fill=BAR)


def _bars_in(canvas, box):
    """Dark bars of the cliff kind inside a pixel box (so the box has detail)."""
    draw = ImageDraw.Draw(canvas)
    for x in range(box[0], box[2], 20):
        draw.rectangle((x, box[1], x + 9, box[3]), fill=BAR)


@given("디테일이 전혀 없는 캔버스", target_fixture="canvas")
def _empty():
    return _flat()


@given("오른쪽 위쪽에 디테일이 가득한 캔버스", target_fixture="canvas")
def _busy_right():
    canvas = _flat()
    _bars(canvas, (0.5, 1.0), TOP_BAND)
    return canvas


def _dark_mass(canvas, x_range):
    """A texture-less dark patch over the top band, standing in for a flat silhouette."""
    left, right = (round(canvas.width * ratio) for ratio in x_range)
    top, bottom = (round(canvas.height * ratio) for ratio in TOP_BAND)
    canvas.paste(DARK, (left, top, right, bottom))


@given("오른쪽 위쪽에 무늬 없는 어두운 덩어리가 있는 캔버스", target_fixture="canvas")
def _dark_mass_on_right():
    canvas = _flat()
    _dark_mass(canvas, (0.5, 1.0))
    return canvas


@given("어두운 하늘의 오른쪽 첫 번째 후보 자리만 밝은 안개가 덮은 캔버스", target_fixture="canvas")
def _fog_on_one_spot():
    canvas = _flat()
    _dark_mass(canvas, (0.0, 1.0))
    half = round(canvas.width * config.MOON_RADIUS_RATIO * config.MOON_WINDOW_RADIUS_RATIO)
    x_ratio, y_ratio = config.MOON_SPOT_X_RATIOS["right"][0], config.MOON_SPOT_Y_RATIOS[0]
    x, y = round(canvas.width * x_ratio), round(canvas.height * y_ratio)
    fog = (x - half, y - half, x + half, y + half)
    canvas.paste(FOG, fog)
    _bars_in(canvas, fog)
    return canvas


@given("위쪽 전체가 무늬 없이 어두운 캔버스", target_fixture="canvas")
def _dark_everywhere():
    canvas = _flat()
    _dark_mass(canvas, (0.0, 1.0))
    return canvas


@given("위쪽 전체에 디테일이 가득한 캔버스", target_fixture="canvas")
def _busy_top():
    canvas = _flat()
    _bars(canvas, (0.0, 1.0), TOP_BAND)
    return canvas


@given(
    parsers.parse(
        "위쪽 전체에 디테일이 가득하고 {side} 쪽 {x:f} 지점 {y:f} 높이만 비어 있는 캔버스"
    ),
    target_fixture="canvas",
)
def _one_calm_spot(side, x, y):
    canvas = _flat()
    _bars(canvas, (0.0, 1.0), TOP_BAND)
    half = round(canvas.width * config.MOON_RADIUS_RATIO * config.MOON_WINDOW_RADIUS_RATIO)
    center = (round(canvas.width * x), round(canvas.height * y))
    canvas.paste(BASE, (center[0] - half, center[1] - half, center[0] + half, center[1] + half))
    return canvas


@given(
    "오른쪽 후보 자리마다 달 원 안만 비어 있고 둘레에 디테일이 있는 캔버스", target_fixture="canvas"
)
def _busy_around_discs():
    canvas = _flat()
    _bars(canvas, (0.5, 1.0), TOP_BAND)
    disc = round(canvas.width * config.MOON_RADIUS_RATIO * 0.8)
    for x_ratio in config.MOON_SPOT_X_RATIOS["right"]:
        for y_ratio in config.MOON_SPOT_Y_RATIOS:
            x, y = round(canvas.width * x_ratio), round(canvas.height * y_ratio)
            canvas.paste(BASE, (x - disc, y - disc, x + disc, y + disc))
    return canvas


@given("왼쪽 위쪽에 약한 디테일이 있고 오른쪽은 비어 있는 캔버스", target_fixture="canvas")
def _faint_left():
    canvas = _flat()
    _bars(canvas, (0.0, 0.5), TOP_BAND, spacing=400)
    return canvas


@when(parsers.parse("{side} 쪽 달 자리를 찾는다"), target_fixture="spot")
def _find(canvas, side, caplog):
    caplog.set_level(logging.INFO, logger=moon_spot.logger.name)
    return moon_spot.find_spot(canvas, side)


@when(parsers.parse("{side} 쪽 달 자리를 찾으려 한다"))
def _try_find(canvas, ctx, side):
    _, ctx["error"] = capture(moon_spot.find_spot, canvas, side)


def _x_ratio(spot, canvas):
    return spot[0] / canvas.width


@then(parsers.parse("달 자리는 {side} 쪽에 있다"))
def _on_side(canvas, spot, side):
    assert spot is not None
    assert (_x_ratio(spot, canvas) < 0.5) == (side == "left")


@then("달 자리는 화면 가운데를 피한다")
def _off_center(canvas, spot):
    assert abs(_x_ratio(spot, canvas) - 0.5) >= 0.15


@then(parsers.parse("달 자리는 화면 높이의 {percent:d}% 보다 위에 있다"))
def _high_enough(canvas, spot, percent):
    assert spot[1] < canvas.height * percent / 100


@then(parsers.parse("달 자리는 화면 가로의 {x:f} 지점 세로의 {y:f} 지점이다"))
def _exact(canvas, spot, x, y):
    assert spot == (round(canvas.width * x), round(canvas.height * y))


@then(parsers.parse("달 자리는 설정의 {side} 쪽 첫 번째 후보 자리이다"))
def _first_candidate(canvas, spot, side):
    expected_x = config.MOON_SPOT_X_RATIOS[side][0]
    expected_y = config.MOON_SPOT_Y_RATIOS[0]
    assert spot == (round(canvas.width * expected_x), round(canvas.height * expected_y))


@then(parsers.re(r'로그에 (?P<fragments>".*") 가 들어 있다'))
def _logged(caplog, fragments):
    text = "\n".join(record.getMessage() for record in caplog.records)
    for fragment in re.findall(r'"([^"]*)"', fragments):
        assert fragment in text


@then("달 자리는 없다")
def _none(spot):
    assert spot is None


@then("달 입력 오류가 발생한다")
def _error(ctx):
    assert isinstance(ctx["error"], ValueError)
