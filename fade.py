"""화면 가림막: 인트로의 레터박스(위·아래 띠)와 화면 전체 페이드(검정·하양).

레터박스와 검정 페이드는 manifest의 ui_black(단색 검정 그림)을 늘려 그린다.
ui_black이 없으면 아무것도 그리지 않는다 (레터박스와 페이드를 건너뛰고 곧바로 넘어간다).
하얀 페이드(지름길 번쩍임)는 하얀 그림이 manifest에 없어서 SDL로 반투명 흰 사각형을 바로 칠한다.
"""

import pico2d
import pico2d.pico2d as pico_core

import config
import resource
from util import clamp

BLACK_SPRITE = "ui_black"
MISSING_NOTE = "레터박스와 페이드를 건너뜁니다"
OPAQUE = 255  # SDL 색·투명도 채널의 최댓값


def _black() -> resource.Sprite | None:
    return resource.find_sprite(BLACK_SPRITE, MISSING_NOTE)


def letterbox() -> None:
    """화면 위·아래에 INTRO_LETTERBOX_H 높이의 검은 띠를 그린다."""
    black = _black()
    if black is None:
        return
    height = config.INTRO_LETTERBOX_H
    black.draw_stretched(0, 0, config.SCREEN_W, height)
    black.draw_stretched(0, config.SCREEN_H - height, config.SCREEN_W, height)


def to_black(alpha: float) -> None:
    """화면 전체를 짙기 alpha(0 투명 ~ 1 새까맘)의 검정으로 덮는다. 맨 마지막에 그려야 모두 덮인다."""
    alpha = clamp(0.0, alpha, 1.0)
    if alpha <= 0.0:
        return
    black = _black()
    if black is None:
        return
    black.draw_stretched(0, 0, config.SCREEN_W, config.SCREEN_H, alpha)


def to_white(alpha: float) -> None:
    """화면 전체를 짙기 alpha(0 투명 ~ 1 새하얌)의 흰색으로 덮는다. 맨 마지막에 그려야 모두 덮인다."""
    alpha = clamp(0.0, alpha, 1.0)
    if alpha <= 0.0:
        return
    renderer = pico_core.renderer
    pico2d.SDL_SetRenderDrawBlendMode(renderer, pico2d.SDL_BLENDMODE_BLEND)
    pico2d.SDL_SetRenderDrawColor(
        renderer, OPAQUE, OPAQUE, OPAQUE, round(OPAQUE * alpha)
    )
    pico2d.SDL_RenderFillRect(renderer, None)  # None이면 화면 전체
    # 다른 단색 칠하기(레이캐스터의 바닥·천장)가 섞이지 않도록 기본 상태로 되돌린다
    pico2d.SDL_SetRenderDrawBlendMode(renderer, pico2d.SDL_BLENDMODE_NONE)
