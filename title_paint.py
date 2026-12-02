"""타이틀 화면 그리기 도우미: 디자인 좌표 상자·글자와 계단식 시간 값.

디자인 좌표는 1280×720 화면의 왼쪽 위가 원점이고, 상자는 (x, y, w, h) = 왼쪽 위
모서리와 크기다. 여기 있는 함수는 모두 gfx.tl_rect / gfx.tl_point를 거쳐 pico2d
좌표(왼쪽 아래 원점)로 바꿔 그린다.
"""

from collections.abc import Iterable
from typing import TypeVar

import config
import gfx
import text
from util import snap

Color = tuple[int, int, int]
DesignBox = tuple[float, float, float, float]  # (x, y, w, h), 디자인 좌표
Value = TypeVar("Value")

COLORS = config.TITLE_COLORS
OPAQUE = gfx.OPAQUE


def alternate(t: float, period: float, first: Value, second: Value) -> Value:
    """주기의 앞 절반은 first, 뒤 절반은 second. 깜박임과 계단식 움직임에 쓴다."""
    return first if t % period < period / 2 else second


def shifted(box: DesignBox, dx: float, dy: float) -> DesignBox:
    """오른쪽으로 dx, 아래로 dy만큼 옮긴 상자."""
    x, y, w, h = box
    return x + dx, y + dy, w, h


def inset(box: DesignBox, px: float) -> DesignBox:
    """네 변을 모두 px만큼 안으로 들인 상자."""
    x, y, w, h = box
    return x + px, y + px, w - 2 * px, h - 2 * px


def fill(box: DesignBox, color: Color, alpha: int = OPAQUE) -> None:
    gfx.fill_rect(*gfx.tl_rect(*box), color, alpha)


def framed(
    box: DesignBox, color: Color, border: int = config.TITLE_BORDER, shadow: int = 0
) -> None:
    """그림자 → shadow 색 바깥 상자 → border만큼 들인 color 상자 순서로 칠한다.

    그림자는 같은 크기의 shadow 색 상자를 (+shadow, +shadow)에 먼저 칠한 것이다.
    """
    dark = COLORS["shadow"]
    if shadow:
        fill(shifted(box, shadow, shadow), dark)
    fill(box, dark)
    fill(inset(box, border), color)


def outline(box: DesignBox, color: Color, px: int) -> None:
    """상자 안쪽 가장자리를 px 두께로 칠한다 (속은 그대로 둔다)."""
    x, y, w, h = box
    fill((x, y, w, px), color)
    fill((x, y + h - px, w, px), color)
    fill((x, y + px, px, h - 2 * px), color)
    fill((x + w - px, y + px, px, h - 2 * px), color)


def batch(boxes: Iterable[DesignBox]) -> gfx.RectBatch:
    """움직이지 않는 디자인 상자들을 한 번에 칠하는 묶음으로."""
    return gfx.RectBatch([gfx.tl_rect(*box) for box in boxes])


def ellipse_batch(box: DesignBox) -> gfx.RectBatch:
    """상자에 꼭 맞는 타원을 가로 띠로 근사한 묶음 (땅 그림자, 동그라미)."""
    rows = gfx.ellipse_rows(*gfx.tl_rect(*box), config.TITLE_ELLIPSE_ROW_PX)
    return gfx.RectBatch(rows)


def line_center(top: float, size: int, bold: bool = False) -> float:
    """위쪽 끝이 top인 글자 줄의 세로 가운데 (디자인 y)."""
    return top + text.line_height(size, bold) / 2


def label(
    string: str,
    x: float,
    center_y: float,
    size: int,
    color: Color,
    bold: bool = False,
    align: str = "left",
) -> None:
    """디자인 좌표에 글자를 그린다. x는 align의 기준점, center_y는 줄의 세로 가운데."""
    px, py = gfx.tl_point(x, center_y)
    text.draw_still(string, snap(px), snap(py), size, color, bold, align)


def spaced_label(
    string: str,
    x: float,
    center_y: float,
    size: int,
    color: Color,
    align: str = "left",
) -> None:
    """label과 같지만 넓은 자간(TITLE_WIDE_SPACING)으로 한 글자씩 그린다."""
    px, py = gfx.tl_point(x, center_y)
    text.draw_spaced(
        string,
        snap(px),
        snap(py),
        size,
        color,
        spacing=config.TITLE_WIDE_SPACING,
        align=align,
    )


def panel_size(
    string: str, size: int, bold: bool, pad: tuple[int, int], border: int
) -> tuple[int, int]:
    """글자를 안쪽 여백(좌우, 위아래)과 테두리째 담는 상자의 크기."""
    pad_x, pad_y = pad
    width = text.measure(string, size, bold) + 2 * (pad_x + border)
    height = text.line_height(size, bold) + 2 * (pad_y + border)
    return width, height


def text_panel(
    string: str,
    box: DesignBox,
    size: int,
    colors: tuple[Color, Color],
    border: int,
    shadow: int,
) -> None:
    """테두리·그림자가 있는 colors[0] 바탕 상자 한가운데에 colors[1] 굵은 글자."""
    background, ink = colors
    framed(box, background, border, shadow)
    x, y, w, h = box
    # 폭이 홀수여도 글자가 여백 한가운데에 오도록, 가운데 x를 글자 정렬처럼 내림한다
    label(string, x + w // 2, y + h / 2, size, ink, bold=True, align="center")
