"""Galmuri11 한글 텍스트 그리기.

pico2d.Font는 draw할 때마다 텍스처를 새로 만들므로, 여기서는 폰트 객체만 크기별로 캐시한다.
"""

import ctypes
from typing import TYPE_CHECKING, Any

import config
import resource

if TYPE_CHECKING:
    from pico2d import Font

_fonts: dict[tuple[int, bool], "Font"] = {}
# draw_still이 만들어 둔 글자 그림 (글자, 크기, 굵게, 색) → pico2d Image
_stills: dict[tuple[str, int, bool, tuple[int, int, int]], Any] = {}


def aligned_left(x: int, text_width: int, align: str) -> int:
    """정렬 기준점 x에서 글자 왼쪽 끝의 x를 구한다."""
    if align == "left":
        return x
    if align == "center":
        return x - text_width // 2
    if align == "right":
        return x - text_width
    raise ValueError(f"알 수 없는 정렬 방식: {align!r} (left / center / right 중 하나)")


def _font(size: int, bold: bool) -> "Font":
    key = (size, bold)
    font = _fonts.get(key)
    if font is None:
        import pico2d  # 지연 import: 캔버스 없이 이 모듈을 import하는 테스트를 위해

        path = resource.require_font_file(
            config.FONT_BOLD if bold else config.FONT_REGULAR
        )
        font = pico2d.load_font(path, size)
        _fonts[key] = font
    return font


def measure(string: str, size: int, bold: bool = False) -> int:
    """글자가 차지하는 가로 픽셀 수."""
    import pico2d

    width, height = ctypes.c_int(0), ctypes.c_int(0)
    pico2d.TTF_SizeUTF8(
        _font(size, bold).font,
        string.encode("utf-8"),
        ctypes.byref(width),
        ctypes.byref(height),
    )
    return width.value


def draw(
    string: str,
    x: int,
    y: int,
    size: int = 24,
    color: tuple[int, int, int] = (255, 255, 255),
    bold: bool = False,
    align: str = "left",
) -> None:
    """(x, y)에 글자를 그린다. y는 글자의 세로 중심, x는 align이 가리키는 기준점이다."""
    if not string:
        return  # 빈 문자열은 SDL_ttf가 표면을 만들지 못한다
    left = aligned_left(x, measure(string, size, bold), align)
    _font(size, bold).draw(left, y, string, color)


def line_height(size: int, bold: bool = False) -> int:
    """글자 한 줄의 높이(px). 디자인의 "글자 줄 위쪽 끝 y"를 세로 가운데로 바꿀 때 쓴다."""
    import pico2d

    return pico2d.TTF_FontHeight(_font(size, bold).font)


def measure_spaced(string: str, size: int, spacing: int, bold: bool = False) -> int:
    """글자 사이를 spacing(px)씩 더 벌렸을 때의 폭. 글자마다 따로 재므로 커닝은 빠진다."""
    if not string:
        return 0
    widths = sum(measure(char, size, bold) for char in string)
    return widths + spacing * (len(string) - 1)


def draw_still(
    string: str,
    x: int,
    y: int,
    size: int = 24,
    color: tuple[int, int, int] = (255, 255, 255),
    bold: bool = False,
    align: str = "left",
) -> None:
    """draw와 같지만 글자 그림을 한 번만 만들어 두고 다시 쓴다 (매 프레임 같은 글자용)."""
    if not string:
        return
    image = _still_image(string, size, bold, color)
    left = aligned_left(x, image.w, align)
    image.draw(left + image.w / 2, y)


def draw_spaced(
    string: str,
    x: int,
    y: int,
    size: int = 24,
    color: tuple[int, int, int] = (255, 255, 255),
    bold: bool = False,
    spacing: int = 0,
    align: str = "left",
) -> None:
    """글자 사이를 spacing(px)씩 더 벌려 그린다 (넓은 자간). 한 글자씩 draw_still로."""
    left = aligned_left(x, measure_spaced(string, size, spacing, bold), align)
    for char in string:
        if not char.isspace():
            draw_still(char, left, y, size, color, bold)
        left += measure(char, size, bold) + spacing


def _still_image(
    string: str, size: int, bold: bool, color: tuple[int, int, int]
) -> Any:
    key = (string, size, bold, color)
    image = _stills.get(key)
    if image is not None:
        return image
    import pico2d
    import pico2d.pico2d as pico_core

    if len(_stills) >= config.TEXT_CACHE_LIMIT:
        _stills.clear()  # 버린 Image는 __del__에서 텍스처를 돌려준다
    red, green, blue = color
    surface = pico2d.TTF_RenderUTF8_Blended(
        _font(size, bold).font,
        string.encode("utf-8"),
        pico2d.SDL_Color(red, green, blue),
    )
    if not surface:
        raise RuntimeError(f"글자 그림을 만들지 못했습니다: {string!r}")
    texture = pico2d.SDL_CreateTextureFromSurface(pico_core.renderer, surface)
    pico2d.SDL_FreeSurface(surface)
    image = pico2d.Image(texture)
    _stills[key] = image
    return image
