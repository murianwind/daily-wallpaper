import io

from PIL import Image, ImageDraw
from pytest_bdd import given, parsers, scenarios, then, when

from support import capture
from wallpaper import composition, config, image_post

scenarios("features/composition.feature")

WIDTH, HEIGHT = 768, 1664
BASE = 140
BAR_WIDTH = 10


def _encode(image):
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _add_bars(image, top_ratio, bottom_ratio, spacing=20):
    """Dark vertical bars across the rows between the two height ratios: a stand-in for detail."""
    draw = ImageDraw.Draw(image)
    top, bottom = round(image.height * top_ratio), round(image.height * bottom_ratio)
    for x in range(0, image.width, spacing):
        draw.rectangle((x, top, x + BAR_WIDTH - 1, bottom), fill=30)


def _flat():
    return Image.new("L", (WIDTH, HEIGHT), BASE)


@given("가운데에만 디테일이 있는 PNG 이미지", target_fixture="raw")
def _middle_only():
    image = _flat()
    _add_bars(image, 0.40, 0.65)
    return _encode(image)


@given(
    "위쪽에 부드러운 번짐이 있고 가운데에 디테일이 있는 PNG 이미지",
    target_fixture="raw",
)
def _soft_sky():
    image = _flat()
    haze = Image.linear_gradient("L").resize((WIDTH, round(HEIGHT * 0.25)))
    image.paste(haze.point(lambda v: 90 + round(v * 0.3)), (0, 0))
    _add_bars(image, 0.40, 0.65)
    return _encode(image)


@given(
    "위쪽과 가운데에 디테일이 있는 PNG 이미지",
    target_fixture="raw",
)
def _top_and_middle():
    image = _flat()
    _add_bars(image, 0.05, 0.22)
    _add_bars(image, 0.40, 0.65)
    return _encode(image)


@given(
    "아래쪽 끝과 가운데에 디테일이 있는 PNG 이미지",
    target_fixture="raw",
)
def _bottom_and_middle():
    image = _flat()
    _add_bars(image, 0.40, 0.65)
    _add_bars(image, 0.82, 0.98)
    return _encode(image)


@given("위쪽에 성긴 디테일이 있고 가운데에 촘촘한 디테일이 있는 PNG 이미지", target_fixture="raw")
def _sparse_top_dense_middle():
    image = _flat()
    _add_bars(image, 0.05, 0.22, spacing=80)
    _add_bars(image, 0.40, 0.65, spacing=20)
    return _encode(image)


def _faint_middle():
    image = _flat()
    _add_bars(image, 0.40, 0.65, spacing=160)
    return image


@given("가운데에 옅은 디테일이 있고 가장자리에 종이 테두리가 있는 PNG 이미지", target_fixture="raw")
def _paper_border():
    """A border 4% in from each side: inside the trimmed margin, so never seen on screen."""
    image = _faint_middle()
    inset_x, inset_y = round(WIDTH * 0.04), round(HEIGHT * 0.04)
    draw = ImageDraw.Draw(image)
    for box in (
        (0, 0, WIDTH, inset_y),
        (0, HEIGHT - inset_y, WIDTH, HEIGHT),
        (0, 0, inset_x, HEIGHT),
        (WIDTH - inset_x, 0, WIDTH, HEIGHT),
    ):
        draw.rectangle(box, fill=235)
    frame = (inset_x, inset_y, WIDTH - inset_x, HEIGHT - inset_y)
    draw.rectangle(frame, outline=20, width=6)
    return _encode(image)


@given("단색 PNG 이미지", target_fixture="raw")
def _plain():
    return _encode(_flat())


@given(
    "위쪽에 가운데보다 더 많은 디테일이 있는 PNG 이미지",
    target_fixture="raw",
)
def _busier_top():
    image = _flat()
    _add_bars(image, 0.02, 0.24, spacing=14)
    _add_bars(image, 0.40, 0.65, spacing=40)
    return _encode(image)


@given("이미지가 아닌 바이트", target_fixture="raw")
def _not_an_image():
    return b"definitely not an image"


@when("구도 점수를 잰다")
def _measure(raw, ctx):
    ctx["score"] = composition.imbalance(raw)


@when("구도 점수를 재려 한다")
def _try_measure(raw, ctx):
    _, ctx["error"] = capture(composition.imbalance, raw)


@then("구도 점수는 기준 이하이다")
def _within_limit(ctx):
    assert ctx["score"] <= config.MAX_IMBALANCE


@then("구도 점수는 기준을 넘는다")
def _over_limit(ctx):
    assert ctx["score"] > config.MAX_IMBALANCE


@then("테두리가 없는 같은 그림과 점수가 같다")
def _same_as_borderless(ctx):
    assert ctx["score"] == composition.imbalance(_encode(_faint_middle()))


@then(parsers.parse("구도 점수는 {expected:d} 이다"))
def _is_exactly(ctx, expected):
    assert ctx["score"] == expected


@then(parsers.parse("구도 점수는 {floor:d} 보다 크다"))
def _above(ctx, floor):
    assert ctx["score"] > floor


@then("이미지 처리 오류가 발생한다")
def _processing_error(ctx):
    assert isinstance(ctx["error"], image_post.ImageProcessingError)
