"""레이캐스터와 계단 챌면이 함께 쓰는 그리기 도구: 거리 어두움, 단색 사각형, 늘여 그릴 텍스처."""

from typing import Any, NamedTuple

import pico2d
import pico2d.pico2d as pico_core

import config
import resource

Color = tuple[int, int, int]

FULL_TINT = 255  # 색을 곱하지 않은 밝기 (SDL_SetTextureColorMod의 최댓값)


class RectPainter:
    """SDL에 바로 단색 사각형을 칠한다. SDL_Rect 하나를 다시 써서 띠 수백 개를 빠르게 그린다.

    좌표는 pico2d처럼 화면 아래가 0이다. [left, right) × [bottom, top)를 칠한다.
    """

    def __init__(self) -> None:
        self._rect = pico2d.SDL_Rect(0, 0, 0, 0)

    def fill(
        self, left: int, bottom: int, right: int, top: int, r: int, g: int, b: int
    ) -> None:
        if right <= left or top <= bottom:
            return
        renderer = pico_core.renderer
        rect = self._rect
        rect.x = left
        rect.y = config.SCREEN_H - top
        rect.w = right - left
        rect.h = top - bottom
        pico2d.SDL_SetRenderDrawColor(renderer, r, g, b, 255)
        pico2d.SDL_RenderFillRect(renderer, rect)


def fog(dist: float) -> float:
    """거리 dist(m)에서의 밝기 비율 (1 = 원래 색)."""
    return 1.0 / (1.0 + dist * config.FOG_K)


def shade(color: Color, ratio: float) -> Color:
    red, green, blue = color
    return int(red * ratio), int(green * ratio), int(blue * ratio)


class Skin(NamedTuple):
    """텍스처로 그리는 면 한 종류. left는 지금 보여 줄 칸의 왼쪽 x(px)다 (문·움직이는 계단)."""

    texture: Any
    left: int
    frame_w: int
    frame_h: int
    frames: int


def load_skin(name: str, frames: int = 1) -> Skin | None:
    """텍스처 이름 → 그리는 데 쓸 값. manifest에도 새 그림 폴더에도 없으면 None (단색으로 그린다).

    frames는 manifest에 없어 새 그림 폴더에서 읽을 때의 가로 칸 수다.
    """
    sprite = resource.find_new_sprite(name, frames)
    if sprite is None:
        return None
    texture = sprite.image.texture
    return Skin(texture, 0, sprite.frame_w, sprite.frame_h, sprite.frames)
