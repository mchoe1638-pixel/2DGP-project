"""타이틀 화면 아래쪽 HUD와 화면 효과.

방광 게이지(87%), 깜박이는 PRESS SPACE, 조작 안내, 최고 기록(BEST), 만든 사람 표기,
그리고 맨 위에 덮는 브라운관 주사선. 글자 위치의 y는 그 글자 줄의 위쪽 끝(디자인 좌표)이다.
"""

import config
import gauge
import gfx
import hud
import progress
import resource
import text
import title_paint as paint
from title_paint import COLORS

GAUGE_LABEL = "BLADDER GAUGE"
PRESS_TEXT = "PRESS SPACE"
HINT_TEXT = "↑↓ 고르기 · SPACE 결정 · ESC 종료"  # title_mode의 키 처리와 맞춘 문구
BEST_LABEL = "BEST "
NO_RECORD = "--:--.--"
CREDIT_TEXT = "© 2026 최명규 · 2D 게임 프로그래밍"
HUNDREDTHS = 100  # 1초 = 100 × 0.01초
SECONDS_PER_MINUTE = 60


class TitleHud:
    """게이지 그림·최고 기록 글자·주사선 묶음은 만들 때 한 번 준비한다."""

    def __init__(self) -> None:
        self._frame = resource.get_sprite(hud.GAUGE_FRAME)
        stage = gauge.stage_for(config.TITLE_GAUGE)
        self._fill = resource.get_sprite(hud.FILL_SHEETS[stage])
        self._percent_color = hud.FILL_COLORS[stage]
        self._best = _best_text(progress.load())
        self._scanlines = paint.batch(_scanline_rows())

    def draw(self, t: float) -> None:
        """게이지 → PRESS SPACE → 조작 안내(가운데) → BEST → 만든 사람(오른쪽 정렬)."""
        self._draw_gauge(t)
        _draw_press(t)
        size = config.TITLE_HINT_SIZE
        center_y = paint.line_center(config.TITLE_HINT_Y, size)
        middle = config.SCREEN_W / 2
        paint.label(HINT_TEXT, middle, center_y, size, COLORS["muted"], align="center")
        self._draw_best()
        right = config.SCREEN_W - config.TITLE_MARGIN
        size = config.TITLE_CREDIT_SIZE
        center_y = paint.line_center(config.TITLE_CREDIT_Y, size)
        paint.label(CREDIT_TEXT, right, center_y, size, COLORS["dim"], align="right")

    def draw_scanlines(self) -> None:
        """화면 전체를 덮는 가로 주사선 (TITLE_SCANLINES로 켜고 끈다)."""
        if config.TITLE_SCANLINES:
            self._scanlines.fill(
                config.TITLE_SCANLINE_COLOR, config.TITLE_SCANLINE_ALPHA
            )

    def _draw_gauge(self, t: float) -> None:
        """게이지 이름 → 그 아래 틀과 채움(원본 크기) → 틀 옆에 깜박이는 "87%"."""
        x, top = config.TITLE_GAUGE_POS
        size = config.TITLE_GAUGE_LABEL_SIZE
        paint.spaced_label(
            GAUGE_LABEL, x, paint.line_center(top, size), size, COLORS["orange"]
        )
        frame_top = top + text.line_height(size) + config.TITLE_GAUGE_LABEL_GAP
        frame_box = (x, frame_top, self._frame.frame_w, self._frame.frame_h)
        left, bottom, _, _ = gfx.tl_rect(*frame_box)
        self._frame.draw_at_origin(left, bottom)
        width = round(self._fill.frame_w * config.TITLE_GAUGE / config.GAUGE_MAX)
        if width > 0:
            inset = hud.GAUGE_INSET
            self._fill.draw_at_origin(left + inset, bottom + inset, width)
        if paint.alternate(t, config.TITLE_BLINK_GAUGE, True, False):
            paint.label(
                f"{config.TITLE_GAUGE}%",
                x + self._frame.frame_w + config.TITLE_GAUGE_PERCENT_GAP,
                frame_top + self._frame.frame_h / 2,
                config.TITLE_GAUGE_PERCENT_SIZE,
                self._percent_color,
                bold=True,
            )

    def _draw_best(self) -> None:
        """오른쪽 정렬: "BEST "(cream) 바로 뒤에 기록(yellow)."""
        size = config.TITLE_BEST_SIZE
        center_y = paint.line_center(config.TITLE_BEST_Y, size)
        right = config.SCREEN_W - config.TITLE_MARGIN
        paint.label(self._best, right, center_y, size, COLORS["yellow"], align="right")
        label_right = right - text.measure(self._best, size)
        paint.label(
            BEST_LABEL, label_right, center_y, size, COLORS["cream"], align="right"
        )


def _best_text(record_book: progress.Progress) -> str:
    """첫 스테이지 최고 기록을 "분:초.00"으로. 기록이 없으면 NO_RECORD."""
    record = record_book.best.get(progress.FIRST_STAGE)
    if record is None:
        return NO_RECORD
    whole, hundredths = divmod(round(record.seconds * HUNDREDTHS), HUNDREDTHS)
    minutes, seconds = divmod(whole, SECONDS_PER_MINUTE)
    return f"{minutes:02d}:{seconds:02d}.{hundredths:02d}"


def _draw_press(t: float) -> None:
    """깜박이는 PRESS SPACE. 오른쪽 아래로 비낀 그림자 글자를 먼저 그린다."""
    if not paint.alternate(t, config.TITLE_BLINK_PRESS, True, False):
        return
    size = config.TITLE_PRESS_SIZE
    center_x = config.SCREEN_W / 2
    center_y = paint.line_center(config.TITLE_PRESS_Y, size, bold=True)
    dx, dy = config.TITLE_PRESS_SHADOW
    paint.label(
        PRESS_TEXT, center_x + dx, center_y + dy, size, COLORS["rust"], True, "center"
    )
    paint.label(PRESS_TEXT, center_x, center_y, size, COLORS["yellow"], True, "center")


def _scanline_rows() -> list[paint.DesignBox]:
    step, px = config.TITLE_SCANLINE_STEP, config.TITLE_SCANLINE_PX
    width = config.SCREEN_W
    return [(0, top, width, px) for top in range(0, config.SCREEN_H, step)]
