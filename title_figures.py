"""타이틀 화면의 앞쪽 그림: 로고(그림자째)와 부제 판, 김급해와 땅 그림자, 땀방울, 말풍선.

로고는 원본 크기, 김급해는 지금 타이틀과 같은 배율로 그린다. 움직임은 모두 두 값 사이를
번갈아 바뀌는 계단식이고, 부드럽게 움직이는 것은 땀방울 낙하뿐이다.
"""

import pico2d

import config
import gfx
import resource
import title_paint as paint
from title_paint import COLORS
from util import snap

LOGO_SHEET = "title_logo"
WADDLE_SHEET = "player_strain_waddle"
SUBTITLE_TEXT = "출근길, 인생 최대의 위기"
BUBBLE_TEXT = "화...화장실...!"
NO_TINT = (255, 255, 255)  # SDL 텍스처 색 배율의 기본값 (물들이지 않음)


class TitleFigures:
    """로고·부제·김급해·땀방울·말풍선. 글자 폭에 맞춘 판의 크기는 만들 때 잰다."""

    def __init__(self) -> None:
        self._logo = resource.get_sprite(LOGO_SHEET)
        self._waddle = resource.get_sprite(WADDLE_SHEET)
        self._frame = 0.0
        self._ground = paint.ellipse_batch(config.TITLE_GROUND_SHADOW)
        self._subtitle = _subtitle_box()
        self._bubble = _bubble_box()

    def update(self, dt: float) -> None:
        self._frame = self._waddle.next_frame(self._frame, dt)

    def draw_logo(self) -> None:
        """어둡게 물들인 로고(그림자) → 로고 → 부제 판."""
        x, y = config.TITLE_LOGO_CENTER
        dx, dy = config.TITLE_LOGO_SHADOW
        texture = self._logo.image.texture
        pico2d.SDL_SetTextureColorMod(texture, *COLORS["shadow"])
        try:
            self._logo.draw(*gfx.tl_point(x + dx, y + dy))
        finally:
            pico2d.SDL_SetTextureColorMod(texture, *NO_TINT)  # 텍스처는 공유된다
        self._logo.draw(*gfx.tl_point(x, y))
        paint.text_panel(
            SUBTITLE_TEXT,
            self._subtitle,
            config.TITLE_SUBTITLE_SIZE,
            (COLORS["orange"], COLORS["ink"]),
            config.TITLE_SUBTITLE_BORDER,
            config.TITLE_SUBTITLE_SHADOW,
        )

    def draw_character(self, t: float) -> None:
        """땅 그림자 → 김급해(들썩임 + 떨림) → 땀방울 → 말풍선."""
        self._ground.fill(COLORS["shadow"], config.TITLE_GROUND_ALPHA)
        feet_x, feet_y = gfx.tl_point(*config.TITLE_WADDLE_FEET)
        scale = config.TITLE_WADDLE_SCALE
        shake = config.TITLE_SHAKE_PX
        bob = paint.alternate(t, config.TITLE_BOB_PERIOD, 0, config.TITLE_BOB_PX)
        # 그림 칸 맨 아래의 빈 줄(FOOT_OFFSET)도 배율만큼 커지므로 그만큼 내린다
        center_y = (
            feet_y + self._waddle.frame_h * scale / 2 - config.FOOT_OFFSET * scale
        )
        self._waddle.draw(
            feet_x + paint.alternate(t, config.TITLE_SHAKE_PERIOD, -shake, shake),
            center_y + bob,
            frame=self._frame,
            scale=scale,
        )
        for drip in config.TITLE_DRIP:
            _draw_drop(t, *drip)
        self._draw_bubble()

    def _draw_bubble(self) -> None:
        """말풍선과, 오른쪽 끝에서 김급해 얼굴 쪽(오른쪽 아래)으로 내려가는 네모 두 개 꼬리."""
        paint.text_panel(
            BUBBLE_TEXT,
            self._bubble,
            config.TITLE_BUBBLE_SIZE,
            (COLORS["cream"], COLORS["ink"]),
            config.TITLE_BORDER,
            config.TITLE_BUBBLE_SHADOW,
        )
        x, y, w, h = self._bubble
        tail, shadow = config.TITLE_BUBBLE_TAIL, config.TITLE_BUBBLE_SHADOW
        first = (x + w, y + h - config.TITLE_BORDER - 2 * tail, tail, tail)
        for step in (first, paint.shifted(first, tail, tail)):
            paint.fill(paint.shifted(step, shadow, shadow), COLORS["shadow"])
            paint.fill(step, COLORS["cream"])


def _draw_drop(t: float, x: float, y: float, period: float, delay: float) -> None:
    """땀방울 하나. 늦게 시작하는 것은 그때까지 보이지 않고, 한 주기 동안 떨어지며 옅어진다."""
    if t < delay:
        return
    phase = (t - delay) % period / period
    fall = config.TITLE_DROP_FALL * phase
    alpha = snap(paint.OPAQUE * (1.0 - phase))
    for dx, dy, w, h in config.TITLE_DROP_SHAPE:
        paint.fill((x + dx, y + fall + dy, w, h), COLORS["blue"], alpha)


def _subtitle_box() -> paint.DesignBox:
    """부제 판: 글자 폭에 맞춘 크기로, 화면 가운데·TITLE_SUBTITLE_Y에 가운데를 둔다."""
    w, h = paint.panel_size(
        SUBTITLE_TEXT,
        config.TITLE_SUBTITLE_SIZE,
        True,
        config.TITLE_SUBTITLE_PAD,
        config.TITLE_SUBTITLE_BORDER,
    )
    x = snap((config.SCREEN_W - w) / 2)
    return x, snap(config.TITLE_SUBTITLE_Y - h / 2), w, h


def _bubble_box() -> paint.DesignBox:
    """말풍선 판: 왼쪽 위 모서리가 TITLE_BUBBLE_POS이고 글자 폭에 맞춘 크기."""
    w, h = paint.panel_size(
        BUBBLE_TEXT,
        config.TITLE_BUBBLE_SIZE,
        True,
        config.TITLE_BUBBLE_PAD,
        config.TITLE_BORDER,
    )
    x, y = config.TITLE_BUBBLE_POS
    return x, y, w, h
