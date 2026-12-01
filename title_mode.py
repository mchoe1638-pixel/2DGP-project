"""타이틀 화면: 로고, 배를 움켜쥐고 걷는 김급해, '시작'과 '게임 설명' 메뉴.

↑↓ 고르기, SPACE 결정 (시작 → 스테이지 선택, 게임 설명 → 설명 화면),
ESC / 창 닫기 → 종료.
"""

from pico2d import (
    SDL_KEYDOWN,
    SDL_QUIT,
    SDLK_DOWN,
    SDLK_ESCAPE,
    SDLK_SPACE,
    SDLK_UP,
    Event,
    clear_canvas,
    get_events,
    update_canvas,
)

import config
import game_framework
import gfx
import help_mode  # 순환 import지만 서로를 호출 시점에 모듈 속성으로만 쓰므로 안전하다
import resource
import stage_select_mode  # 순환 import지만 서로를 호출 시점에 모듈 속성으로만 쓰므로 안전하다
import text
from util import clamp

CENTER_X = config.SCREEN_W // 2
LOGO_POS = (CENTER_X, 440)
WADDLE_POS = (1030, 270)

MENU_LABELS = ("시작", "게임 설명")
MENU_TOP_Y = 270  # 첫 항목의 세로 중심
MENU_GAP = 60
MENU_SIZE = 33
MENU_COLOR = (253, 246, 227)
MENU_SELECTED_COLOR = (255, 224, 102)
CURSOR_TEXT = "▶"
CURSOR_GAP = 16  # "▶"와 고른 항목 글자 사이

HINT_TEXT = "↑↓ 고르기 · SPACE 결정 · ESC 종료"
HINT_Y = 120
HINT_SIZE = 22

logo: resource.Sprite  # init()에서 채운다
waddle: resource.Sprite
selected = 0  # 고른 메뉴 번호 (MENU_LABELS의 순서)
elapsed = 0.0
waddle_frame = 0.0


def blink_visible(t: float, period: float) -> bool:
    """깜박임 주기의 앞 절반 동안만 보인다."""
    return t % period < period / 2


def init() -> None:
    global logo, waddle, selected, elapsed, waddle_frame
    logo = resource.get_sprite("title_logo")
    waddle = resource.get_sprite("player_strain_waddle")
    selected = 0
    elapsed = 0.0
    waddle_frame = 0.0


def finish() -> None:
    pass


def pause() -> None:
    pass


def resume() -> None:
    pass


def move(step: int) -> None:
    """step만큼 메뉴를 옮긴다. 첫 항목과 마지막 항목에서 멈춘다."""
    global selected
    selected = clamp(0, selected + step, len(MENU_LABELS) - 1)


def choose() -> None:
    """고른 항목의 화면으로 간다."""
    modes = (stage_select_mode, help_mode)  # MENU_LABELS와 같은 순서
    game_framework.change_mode(modes[selected])


def handle_event(event: Event) -> None:
    if event.type == SDL_QUIT:
        game_framework.quit()
    elif event.type != SDL_KEYDOWN:
        return
    elif event.key == SDLK_ESCAPE:
        game_framework.quit()
    elif event.key == SDLK_UP:
        move(-1)
    elif event.key == SDLK_DOWN:
        move(1)
    elif event.key == SDLK_SPACE:
        choose()


def handle_events() -> None:
    for event in get_events():
        handle_event(event)


def update() -> None:
    global elapsed, waddle_frame
    dt = game_framework.frame_time
    elapsed += dt
    waddle_frame = waddle.next_frame(waddle_frame, dt)


def draw() -> None:
    clear_canvas()
    gfx.fill_screen(config.TITLE_BG_COLOR)
    logo.draw(*LOGO_POS)
    waddle.draw(*WADDLE_POS, frame=waddle_frame, scale=config.TITLE_WADDLE_SCALE)
    for index, label in enumerate(MENU_LABELS):
        _draw_menu_item(index, label)
    text.draw(
        HINT_TEXT,
        CENTER_X,
        HINT_Y,
        size=HINT_SIZE,
        color=MENU_COLOR,
        align="center",
    )
    update_canvas()


def _draw_menu_item(index: int, label: str) -> None:
    """메뉴 한 줄. 고른 항목은 강조색 굵은 글씨이고, 앞의 "▶"가 깜박인다."""
    y = MENU_TOP_Y - index * MENU_GAP
    is_selected = index == selected
    text.draw(
        label,
        CENTER_X,
        y,
        size=MENU_SIZE,
        color=MENU_SELECTED_COLOR if is_selected else MENU_COLOR,
        bold=is_selected,
        align="center",
    )
    if is_selected and blink_visible(elapsed, config.TITLE_BLINK_PERIOD):
        half_width = text.measure(label, MENU_SIZE, bold=True) // 2
        text.draw(
            CURSOR_TEXT,
            CENTER_X - half_width - CURSOR_GAP,
            y,
            size=MENU_SIZE,
            color=MENU_SELECTED_COLOR,
            align="right",
        )
