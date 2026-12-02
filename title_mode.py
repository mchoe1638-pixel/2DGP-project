"""타이틀 화면 "급해역 승강장": 로고, 덜덜 떠는 김급해, '시작'과 '게임 설명' 메뉴.

↑↓ 고르기, SPACE 결정 (시작 → 스테이지 선택, 게임 설명 → 설명 화면),
ESC / 창 닫기 → 종료. 배경은 title_scene, 로고·김급해는 title_figures,
아래쪽 HUD와 주사선은 title_hud가 그리고, 여기서는 메뉴 창만 그린다.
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
import help_mode  # 순환 import지만 서로를 호출 시점에 모듈 속성으로만 쓰므로 안전하다
import stage_select_mode  # 순환 import지만 서로를 호출 시점에 모듈 속성으로만 쓰므로 안전하다
import text
import title_paint as paint
from title_figures import TitleFigures
from title_hud import TitleHud
from title_paint import COLORS
from title_scene import TitleScene
from util import clamp, snap

MENU_LABELS = ("시작", "게임 설명")
CURSOR_TEXT = "▶"

scene: TitleScene  # init()에서 채운다
figures: TitleFigures
bottom_hud: TitleHud
selected = 0  # 고른 메뉴 번호 (MENU_LABELS의 순서)
elapsed = 0.0  # 타이틀에 들어온 뒤 흐른 시간(초). 모든 깜박임·움직임의 기준
menu_left = 0  # 메뉴 줄 묶음의 왼쪽 x (디자인 좌표). "▶"가 이 자리에 온다


def blink_visible(t: float, period: float) -> bool:
    """깜박임 주기의 앞 절반 동안만 보인다."""
    return paint.alternate(t, period, True, False)


def init() -> None:
    global scene, figures, bottom_hud, selected, elapsed, menu_left
    scene = TitleScene()
    figures = TitleFigures()
    bottom_hud = TitleHud()
    selected = 0
    elapsed = 0.0
    menu_left = _menu_left()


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
    global elapsed
    dt = game_framework.frame_time
    elapsed += dt
    figures.update(dt)


def draw() -> None:
    """뒤에서 앞으로: 승강장 → 로고·부제 → 메뉴 창 → 김급해·말풍선 → HUD → 주사선."""
    clear_canvas()
    scene.draw(elapsed)
    figures.draw_logo()
    _draw_menu()
    figures.draw_character(elapsed)
    bottom_hud.draw(elapsed)
    bottom_hud.draw_scanlines()
    update_canvas()


def _menu_left() -> int:
    """메뉴 줄 묶음("▶" 자리 + 가장 긴 이름)을 창 가운데에 둘 때의 왼쪽 x."""
    x, _, w, _ = config.TITLE_MENU_BOX
    size = config.TITLE_MENU_SIZES[0]
    widest = max(text.measure(label, size, bold=True) for label in MENU_LABELS)
    return snap(x + (w - config.TITLE_MENU_INDENT - widest) / 2)


def _draw_menu() -> None:
    """픽셀 테두리 창(그림자 → shadow → cream → 안쪽 bg)과 위에서부터 메뉴 줄."""
    box = config.TITLE_MENU_BOX
    paint.framed(box, COLORS["cream"], shadow=config.TITLE_MENU_SHADOW)
    paint.fill(paint.inset(box, 2 * config.TITLE_BORDER), COLORS["bg"])
    _, y, _, h = box
    gap = config.TITLE_MENU_ROW_GAP
    first = y + h / 2 - gap * (len(MENU_LABELS) - 1) / 2
    for index, label in enumerate(MENU_LABELS):
        _draw_menu_item(index, label, first + index * gap)


def _draw_menu_item(index: int, label: str, center_y: float) -> None:
    """고른 줄은 "▶" + 굵은 노란 이름이고 "▶"만 깜박인다. 나머지는 "▶" 자리만큼 들인다."""
    name_x = menu_left + config.TITLE_MENU_INDENT
    selected_size, other_size = config.TITLE_MENU_SIZES
    if index != selected:
        paint.label(label, name_x, center_y, other_size, COLORS["cream"])
        return
    yellow = COLORS["yellow"]
    if blink_visible(elapsed, config.TITLE_BLINK_CURSOR):
        paint.label(CURSOR_TEXT, menu_left, center_y, selected_size, yellow, True)
    paint.label(label, name_x, center_y, selected_size, yellow, bold=True)
