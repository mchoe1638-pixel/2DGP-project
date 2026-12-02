"""타이틀 배경 "급해역 승강장": 천장·형광등, 타일 벽, 역 이름판, WC 표지판, 전동차, 바닥.

움직이지 않는 반복 무늬(벽 줄눈, 바닥 이음매, 안전선 띠)는 만들 때 한 번 계산해
gfx.RectBatch로 묶어 둔다. 묶음은 화면 밖 부분을 잘라 내고 보이는 사각형만 남기며,
매 프레임 SDL_RenderFillRects 한 번으로 칠한다.
"""

from itertools import accumulate

import config
import text
import title_paint as paint
from title_paint import COLORS
from util import snap

STATION_BADGE = "급"  # 첫 줄 주황 동그라미 안 글자
STATION_NAME = "급해역"
STATION_ROMAN = "GEUPHAE STN."
STATION_PREV = "◀ 회사앞"
STATION_NEXT = "화장실 ▶"
WC_TEXTS = ("WC", "▶", "120m")  # 왼쪽부터. 크기는 TITLE_WC_SIZES
WC_BOLD = (True, True, False)
WC_ARROW = 1  # WC_TEXTS에서 좌우로 움직이는 화살표의 번호


class TitleScene:
    """승강장 배경. 만들 때 반복 무늬와 표지판 글자 자리를 한 번 계산해 둔다."""

    def __init__(self) -> None:
        self._grout = paint.batch(_grout_lines())
        self._seams = paint.batch(_floor_seams())
        self._stripes = paint.batch(_safety_stripes())
        self._badge_box, self._name_x = _station_title_layout()
        self._badge = paint.ellipse_batch(self._badge_box)
        self._wc_lefts = _wc_layout()

    def draw(self, t: float) -> None:
        """뒤에서 앞으로: 천장 → 벽 → 표지판 둘 → 전동차 → 바닥."""
        _draw_ceiling(t)
        self._draw_wall()
        self._draw_station_board()
        self._draw_wc_sign(t)
        _draw_train()
        self._draw_floor()

    def _draw_wall(self) -> None:
        paint.fill(config.TITLE_WALL, COLORS["wall"])
        self._grout.fill(COLORS["grout"])
        for x, y, w, h, name in config.TITLE_WALL_BANDS:
            paint.fill((x, y, w, h), COLORS[name])

    def _draw_station_board(self) -> None:
        """역 이름판: (급) 급해역 / GEUPHAE STN. / ◀ 회사앞 … 화장실 ▶."""
        board = config.TITLE_STATION_BOARD
        paint.framed(board, COLORS["cream"], shadow=config.TITLE_SHADOW)
        badge_size, name_size, roman_size, end_size = config.TITLE_STATION_SIZES
        first, second, third = config.TITLE_STATION_ROWS
        self._badge.fill(COLORS["orange"])
        badge_x, _, badge_w, _ = self._badge_box
        paint.label(
            STATION_BADGE,
            badge_x + badge_w / 2,
            first,
            badge_size,
            COLORS["cream"],
            bold=True,
            align="center",
        )
        paint.label(STATION_NAME, self._name_x, first, name_size, COLORS["ink"], True)
        x, _, w, _ = board
        paint.spaced_label(
            STATION_ROMAN, x + w / 2, second, roman_size, COLORS["label"], "center"
        )
        edge = config.TITLE_BORDER + config.TITLE_STATION_PAD
        paint.label(STATION_PREV, x + edge, third, end_size, COLORS["ink"])
        paint.label(
            STATION_NEXT, x + w - edge, third, end_size, COLORS["rust"], True, "right"
        )

    def _draw_wc_sign(self, t: float) -> None:
        """천장에 매단 노란 WC 표지판. 가운데 "▶"만 계단식으로 좌우로 움직인다."""
        for cord in config.TITLE_WC_CORDS:
            paint.fill(cord, COLORS["label"])
        board = config.TITLE_WC_BOARD
        paint.framed(board, COLORS["yellow"], shadow=config.TITLE_SHADOW)
        _, y, _, h = board
        shift = paint.alternate(
            t, config.TITLE_ARROW_PERIOD, 0, config.TITLE_ARROW_SHIFT
        )
        items = zip(WC_TEXTS, config.TITLE_WC_SIZES, WC_BOLD, self._wc_lefts)
        for index, (string, size, bold, left) in enumerate(items):
            x = left + shift if index == WC_ARROW else left
            paint.label(string, x, y + h / 2, size, COLORS["ink"], bold)

    def _draw_floor(self) -> None:
        """바닥 → 이음매 → 안전선(노란 칸 + 띠). 안전선이 이음매 위를 덮는다."""
        paint.fill(config.TITLE_FLOOR, COLORS["ceiling"])
        self._seams.fill(COLORS["seam"])
        paint.fill(config.TITLE_SAFETY_LINE, COLORS["yellow"])
        self._stripes.fill(COLORS["stripe"])


def _draw_ceiling(t: float) -> None:
    """천장과 형광등 넷. TITLE_FLICKER_LIGHT번 형광등만 주기 끝에서 잠깐 어두워진다."""
    paint.fill(config.TITLE_CEILING, COLORS["ceiling"])
    paint.fill(config.TITLE_CEILING_EDGE, COLORS["shadow"])
    period = config.TITLE_FLICKER_PERIOD
    is_dimmed = t % period >= period - config.TITLE_FLICKER_DIM
    for index, x in enumerate(config.TITLE_LIGHT_XS):
        is_dim = is_dimmed and index == config.TITLE_FLICKER_LIGHT
        _draw_light(x, config.TITLE_FLICKER_ALPHA if is_dim else paint.OPAQUE)


def _draw_light(x: float, alpha: int) -> None:
    """형광등 하나와 가운데가 같은 빛무리. 빛무리도 형광등 밝기에 맞춰 흐려진다."""
    w, h = config.TITLE_LIGHT_SIZE
    glow_w, glow_h = config.TITLE_GLOW_SIZE
    y = config.TITLE_LIGHT_Y
    glow = (x - (glow_w - w) / 2, y - (glow_h - h) / 2, glow_w, glow_h)
    glow_alpha = round(config.TITLE_GLOW_ALPHA * alpha / paint.OPAQUE)
    paint.fill(glow, COLORS["cream"], glow_alpha)
    paint.fill((x, y, w, h), COLORS["cream"], alpha)


def _draw_train() -> None:
    """화면 왼쪽 밖으로 잘린 전동차. 반투명 창은 차체 위에 칠하고 테두리를 나중에 두른다."""
    border = config.TITLE_BORDER
    paint.framed(config.TITLE_TRAIN_BODY, COLORS["train"])
    paint.fill(config.TITLE_TRAIN_BAND, COLORS["orange"])
    windows = config.TITLE_TRAIN_WINDOWS
    for window in windows:
        glass = paint.inset(window, border)
        paint.fill(glass, COLORS["window"], config.TITLE_WINDOW_ALPHA)
    for passenger in config.TITLE_PASSENGERS:
        paint.fill(passenger, COLORS["grout"])
    for window in windows:
        paint.outline(window, COLORS["shadow"], border)
    paint.framed(config.TITLE_TRAIN_DOOR, COLORS["door"])


def _grout_lines() -> list[paint.DesignBox]:
    """벽 타일 줄눈: 벽 왼쪽 위 모서리에서부터 같은 간격의 세로줄과 가로줄."""
    x, y, w, h = config.TITLE_WALL
    step, px = config.TITLE_GROUT_STEP, config.TITLE_GROUT_PX
    columns = [(left, y, px, h) for left in range(x, x + w, step)]
    rows = [(x, top, w, px) for top in range(y, y + h, step)]
    return columns + rows


def _floor_seams() -> list[paint.DesignBox]:
    x, y, w, h = config.TITLE_FLOOR
    step, px = config.TITLE_SEAM_STEP, config.TITLE_SEAM_PX
    return [(left, y, px, h) for left in range(x, x + w, step)]


def _safety_stripes() -> list[paint.DesignBox]:
    """안전선의 노란 칸 사이 띠: 노란 칸 하나가 끝날 때마다 하나씩."""
    x, y, w, h = config.TITLE_SAFETY_LINE
    block, stripe = config.TITLE_SAFETY_STRIPE
    lefts = range(x + block, x + w, block + stripe)
    return [(left, y, stripe, h) for left in lefts]


def _station_title_layout() -> tuple[paint.DesignBox, float]:
    """첫 줄 "(급) 급해역"을 판 가운데에 놓았을 때의 동그라미 상자와 "급해역"의 왼쪽 x."""
    x, _, w, _ = config.TITLE_STATION_BOARD
    badge, gap = config.TITLE_STATION_BADGE, config.TITLE_STATION_GAP
    name_size = config.TITLE_STATION_SIZES[1]
    group = badge + gap + text.measure(STATION_NAME, name_size, bold=True)
    left = snap(x + (w - group) / 2)
    row = config.TITLE_STATION_ROWS[0]
    return (left, row - badge / 2, badge, badge), left + badge + gap


def _wc_layout() -> tuple[int, ...]:
    """WC 표지판 글자 셋의 왼쪽 x. 셋을 TITLE_WC_GAP 간격으로 묶어 판 가운데에 둔다."""
    x, _, w, _ = config.TITLE_WC_BOARD
    gap = config.TITLE_WC_GAP
    sizes = zip(WC_TEXTS, config.TITLE_WC_SIZES, WC_BOLD)
    widths = [text.measure(string, size, bold) for string, size, bold in sizes]
    first = x + (w - sum(widths) - gap * (len(widths) - 1)) / 2
    starts = accumulate((width + gap for width in widths[:-1]), initial=first)
    return tuple(snap(start) for start in starts)
