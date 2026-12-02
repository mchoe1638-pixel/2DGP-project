"""작은 그리기 도우미: 단색 사각형(반투명 포함), 디자인 좌표 변환, 타원 근사."""

import math
from collections.abc import Sequence
from typing import Any

import pico2d
import pico2d.pico2d as pico_core
from pico2d import draw_rectangle

import config
from util import snap

Color = tuple[int, int, int]
Box = tuple[float, float, float, float]  # (left, bottom, right, top), pico2d 좌표

OPAQUE = 255  # 불투명도의 최댓값. 이보다 작으면 섞어 칠한다

_fill_area = pico2d.SDL_Rect(0, 0, 0, 0)  # fill_rect가 매번 다시 쓰는 사각형


def fill_screen(color: Color) -> None:
    """화면 전체를 한 색으로 칠한다 (draw_rectangle 좌표는 끝점을 포함한다)."""
    red, green, blue = color
    draw_rectangle(
        0, 0, config.SCREEN_W - 1, config.SCREEN_H - 1, red, green, blue, 255, True
    )


def fill_box(left: int, bottom: int, right: int, top: int, color: Color) -> None:
    """[left, right) × [bottom, top) 영역을 한 색으로 칠한다 (오른쪽·위쪽 끝은 칠하지 않는다)."""
    if right <= left or top <= bottom:
        return
    red, green, blue = color
    draw_rectangle(left, bottom, right - 1, top - 1, red, green, blue, 255, True)


def outline_box(
    left: float, bottom: float, right: float, top: float, color: Color
) -> None:
    """속이 빈 사각형 테두리 (충돌 상자 표시 등)."""
    red, green, blue = color
    draw_rectangle(
        int(left), int(bottom), int(right), int(top), red, green, blue, 255, False
    )


def tl_rect(x: float, y: float, w: float, h: float) -> Box:
    """디자인 좌표(왼쪽 위 원점) 상자 (x, y, w, h)를 pico2d의 (left, bottom, right, top)로."""
    return x, config.SCREEN_H - y - h, x + w, config.SCREEN_H - y


def tl_center(x: float, y: float, w: float, h: float) -> tuple[float, float]:
    """디자인 좌표 상자의 가운데를 pico2d 좌표로."""
    return x + w / 2, config.SCREEN_H - y - h / 2


def tl_point(x: float, y: float) -> tuple[float, float]:
    """디자인 좌표의 한 점을 pico2d 좌표로."""
    return x, config.SCREEN_H - y


def fill_rect(
    left: float,
    bottom: float,
    right: float,
    top: float,
    color: Color,
    alpha: int = OPAQUE,
) -> None:
    """[left, right) × [bottom, top)을 SDL로 바로 칠한다 (painter.RectPainter와 같은 방식).

    alpha가 255보다 작으면 섞기(BLEND)로 칠하고 원래 방식(NONE)으로 되돌린다.
    """
    if alpha <= 0:
        return
    area = _sdl_area(left, bottom, right, top, _fill_area)
    if area is None:
        return
    renderer = pico_core.renderer
    _begin_fill(renderer, color, alpha)
    pico2d.SDL_RenderFillRect(renderer, area)
    _end_fill(renderer, alpha)


def ellipse_rows(
    left: float, bottom: float, right: float, top: float, row_px: int
) -> list[Box]:
    """상자에 꼭 맞는 타원을 row_px 높이의 가로 띠들로 근사한다 (땅 그림자, 동그라미)."""
    if right <= left or top <= bottom or row_px <= 0:
        return []
    center_x, center_y = (left + right) / 2, (bottom + top) / 2
    half_w, half_h = (right - left) / 2, (top - bottom) / 2
    rows: list[Box] = []
    row_bottom = bottom
    while row_bottom < top:
        row_top = min(row_bottom + row_px, top)
        offset = ((row_bottom + row_top) / 2 - center_y) / half_h
        half = half_w * math.sqrt(max(0.0, 1.0 - offset * offset))
        rows.append((center_x - half, row_bottom, center_x + half, row_top))
        row_bottom = row_top
    return rows


class RectBatch:
    """움직이지 않는 사각형 여러 개를 SDL_RenderFillRects 한 번으로 칠한다.

    화면 밖으로 나간 부분은 만들 때 잘라 내고, 다 잘린 사각형은 빼 둔다.
    """

    def __init__(self, boxes: Sequence[Box]) -> None:
        areas = [_sdl_area(*box, pico2d.SDL_Rect(0, 0, 0, 0)) for box in boxes]
        visible = [area for area in areas if area is not None]
        self._count = len(visible)
        self._areas = (pico2d.SDL_Rect * self._count)(*visible)

    def fill(self, color: Color, alpha: int = OPAQUE) -> None:
        if self._count == 0 or alpha <= 0:
            return
        renderer = pico_core.renderer
        _begin_fill(renderer, color, alpha)
        pico2d.SDL_RenderFillRects(renderer, self._areas, self._count)
        _end_fill(renderer, alpha)


def _sdl_area(
    left: float, bottom: float, right: float, top: float, area: Any
) -> Any:
    """상자를 화면 안으로 자르고 정수로 맞춰 area(SDL_Rect, 위가 0)에 담는다. 비면 None."""
    left, right = max(0, snap(left)), min(config.SCREEN_W, snap(right))
    bottom, top = max(0, snap(bottom)), min(config.SCREEN_H, snap(top))
    if right <= left or top <= bottom:
        return None
    area.x, area.y = left, config.SCREEN_H - top
    area.w, area.h = right - left, top - bottom
    return area


def _begin_fill(renderer: Any, color: Color, alpha: int) -> None:
    if alpha < OPAQUE:
        pico2d.SDL_SetRenderDrawBlendMode(renderer, pico2d.SDL_BLENDMODE_BLEND)
    red, green, blue = color
    pico2d.SDL_SetRenderDrawColor(renderer, red, green, blue, min(snap(alpha), OPAQUE))


def _end_fill(renderer: Any, alpha: int) -> None:
    if alpha < OPAQUE:
        pico2d.SDL_SetRenderDrawBlendMode(renderer, pico2d.SDL_BLENDMODE_NONE)
