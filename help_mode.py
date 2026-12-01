"""게임 설명 화면: 조작키와 게이지 규칙, 아이템, 방해꾼을 여러 쪽에 나눠 보여 준다.

←→ 쪽 넘기기 (첫 쪽과 마지막 쪽에서 멈춘다), ESC → 타이틀, 창 닫기 → 종료.
글과 그림 이름은 help_data에 있다.
"""

from collections.abc import Callable
from functools import partial

from pico2d import (
    SDL_KEYDOWN,
    SDL_QUIT,
    SDLK_ESCAPE,
    SDLK_LEFT,
    SDLK_RIGHT,
    Event,
    clear_canvas,
    get_events,
    update_canvas,
)

import config
import game_framework
import gfx
import help_data
import resource
import text
import title_mode  # 순환 import지만 서로를 호출 시점에 모듈 속성으로만 쓰므로 안전하다
from util import clamp

CENTER_X = config.SCREEN_W // 2

page = 0  # 보고 있는 쪽 (0부터)


def init() -> None:
    global page
    page = 0


def finish() -> None:
    pass


def pause() -> None:
    pass


def resume() -> None:
    pass


def turn(step: int) -> None:
    """step만큼 쪽을 넘긴다. 첫 쪽과 마지막 쪽에서 멈춘다."""
    global page
    page = clamp(0, page + step, len(PAGES) - 1)


def handle_event(event: Event) -> None:
    if event.type == SDL_QUIT:
        game_framework.quit()
    elif event.type != SDL_KEYDOWN:
        return
    elif event.key == SDLK_ESCAPE:
        game_framework.change_mode(title_mode)
    elif event.key == SDLK_LEFT:
        turn(-1)
    elif event.key == SDLK_RIGHT:
        turn(1)


def handle_events() -> None:
    for event in get_events():
        handle_event(event)


def update() -> None:
    """움직이는 것이 없다."""


def draw() -> None:
    clear_canvas()
    gfx.fill_screen(config.TITLE_BG_COLOR)
    title, draw_body = PAGES[page]
    _draw_headline(title)
    draw_body()
    _draw_footer()
    update_canvas()


# ---------------------------------------------------------------- 모든 쪽
def _draw_headline(title: str) -> None:
    text.draw(
        f"게임 설명 · {title}",
        CENTER_X,
        config.GUIDE_HEADLINE_Y,
        size=config.GUIDE_HEADLINE_SIZE,
        color=config.GUIDE_ACCENT_COLOR,
        bold=True,
        align="center",
    )


def _draw_footer() -> None:
    text.draw(
        f"{page + 1} / {len(PAGES)}    ←→ 넘기기 · ESC 첫 화면",
        CENTER_X,
        config.GUIDE_FOOTER_Y,
        size=config.GUIDE_TEXT_SIZE,
        color=config.GUIDE_TEXT_COLOR,
        align="center",
    )


# ---------------------------------------------------------------- 1쪽: 조작키와 게이지
def _draw_controls() -> None:
    """목표 한 줄, 왼쪽 단은 조작키, 오른쪽 단은 게이지 규칙."""
    text.draw(
        help_data.GOAL_TEXT,
        CENTER_X,
        config.GUIDE_GOAL_Y,
        size=config.GUIDE_TITLE_SIZE,
        color=config.GUIDE_ACCENT_COLOR,
        bold=True,
        align="center",
    )
    _draw_section("조작키", config.GUIDE_KEYS_LEFT)
    _draw_section("참을성 게이지", config.GUIDE_RULES_LEFT)
    for index, (keys, action) in enumerate(help_data.KEY_ROWS):
        _draw_key_row(_row_y(index), keys, action)
    for index, rule in enumerate(help_data.GAUGE_RULES):
        text.draw(
            rule,
            config.GUIDE_RULES_LEFT,
            _row_y(index),
            size=config.GUIDE_TEXT_SIZE,
            color=config.GUIDE_TEXT_COLOR,
        )


def _row_y(index: int) -> int:
    return config.GUIDE_ROW_TOP_Y - index * config.GUIDE_ROW_GAP


def _draw_section(title: str, left: int) -> None:
    text.draw(
        title,
        left,
        config.GUIDE_SECTION_Y,
        size=config.GUIDE_TITLE_SIZE,
        color=config.GUIDE_ACCENT_COLOR,
        bold=True,
    )


def _draw_key_row(y: int, keys: str, action: str) -> None:
    """키 이름을 적은 칸과, 그 오른쪽에 그 키가 하는 일."""
    left = config.GUIDE_KEYS_LEFT
    right = left + config.GUIDE_KEY_W
    half = config.GUIDE_KEY_H // 2
    gfx.fill_box(left, y - half, right, y + half, config.GUIDE_CARD_COLOR)
    text.draw(
        keys,
        left + config.GUIDE_KEY_W // 2,
        y,
        size=config.GUIDE_TEXT_SIZE,
        color=config.GUIDE_CARD_INK,
        bold=True,
        align="center",
    )
    text.draw(
        action,
        config.GUIDE_ACTION_LEFT,
        y,
        size=config.GUIDE_TEXT_SIZE,
        color=config.GUIDE_TEXT_COLOR,
    )


# ---------------------------------------------------------------- 2쪽: 아이템
def _draw_items() -> None:
    count = len(help_data.ITEMS)
    step = config.GUIDE_ITEM_W + config.GUIDE_ITEM_GAP
    left = CENTER_X - (count * step - config.GUIDE_ITEM_GAP) // 2
    for index, entry in enumerate(help_data.ITEMS):
        _draw_item_card(left + index * step, entry)
    text.draw(
        help_data.ITEM_NOTE,
        CENTER_X,
        config.GUIDE_ITEM_NOTE_Y,
        size=config.GUIDE_TEXT_SIZE,
        color=config.GUIDE_ACCENT_COLOR,
        align="center",
    )


def _draw_item_card(left: int, entry: help_data.Entry) -> None:
    """아이템 카드 한 장: 위에 그림, 아래에 이름과 효과."""
    middle = left + config.GUIDE_ITEM_W // 2
    gfx.fill_box(
        left,
        config.GUIDE_ITEM_BOTTOM,
        left + config.GUIDE_ITEM_W,
        config.GUIDE_ITEM_TOP,
        config.GUIDE_CARD_COLOR,
    )
    _draw_picture(
        entry, middle, config.GUIDE_ITEM_SPRITE_Y, config.GUIDE_ITEM_SPRITE_SCALE
    )
    text.draw(
        entry.name,
        middle,
        config.GUIDE_ITEM_NAME_Y,
        size=config.GUIDE_TITLE_SIZE,
        color=config.GUIDE_CARD_INK,
        bold=True,
        align="center",
    )
    for index, line in enumerate(entry.lines):
        text.draw(
            line,
            middle,
            config.GUIDE_ITEM_LINE_Y - index * config.GUIDE_ITEM_LINE_GAP,
            size=config.GUIDE_TEXT_SIZE,
            color=config.GUIDE_CARD_INK,
            align="center",
        )


def _draw_picture(entry: help_data.Entry, x: int, y: int, scale: int = 1) -> None:
    """칸의 그림 첫 프레임을 (x, y)에 중심을 맞춰 그린다. 그림이 없는 칸은 비워 둔다."""
    if entry.sprite is not None:
        resource.get_sprite(entry.sprite).draw(x, y, scale=scale)


# ---------------------------------------------------------------- 3쪽부터: 방해꾼
def _draw_obstacles(entries: tuple[help_data.Entry, ...]) -> None:
    """방해꾼 칸을 왼쪽에서 오른쪽, 위에서 아래 순서로 놓는다."""
    step_x = config.GUIDE_CELL_W + config.GUIDE_CELL_GAP_X
    step_y = config.GUIDE_CELL_H + config.GUIDE_CELL_GAP_Y
    grid_left = (
        CENTER_X - (config.GUIDE_COLUMNS * step_x - config.GUIDE_CELL_GAP_X) // 2
    )
    for index, entry in enumerate(entries):
        row, column = divmod(index, config.GUIDE_COLUMNS)
        _draw_cell(
            grid_left + column * step_x, config.GUIDE_GRID_TOP - row * step_y, entry
        )


def _draw_cell(left: int, top: int, entry: help_data.Entry) -> None:
    """방해꾼 한 칸: 왼쪽에 그림, 오른쪽에 이름·생기는 일·피하는 법."""
    bottom = top - config.GUIDE_CELL_H
    gfx.fill_box(left, bottom, left + config.GUIDE_CELL_W, top, config.GUIDE_CARD_COLOR)
    _draw_picture(
        entry, left + config.GUIDE_SPRITE_X, bottom + config.GUIDE_CELL_H // 2
    )
    x = left + config.GUIDE_CELL_TEXT_X
    text.draw(
        entry.name,
        x,
        top - config.GUIDE_NAME_DROP,
        size=config.GUIDE_TITLE_SIZE,
        color=config.GUIDE_CARD_INK,
        bold=True,
    )
    for index, line in enumerate(entry.lines):
        text.draw(
            line,
            x,
            top - config.GUIDE_LINE_DROP - index * config.GUIDE_LINE_GAP,
            size=config.GUIDE_TEXT_SIZE,
            color=config.GUIDE_CARD_INK,
        )
    text.draw(
        f"→ {entry.tip}",
        x,
        top - config.GUIDE_TIP_DROP,
        size=config.GUIDE_TEXT_SIZE,
        color=config.GUIDE_TIP_COLOR,
        bold=True,
    )


# 쪽 제목과 본문을 그리는 함수. 그리기 함수가 모두 정의된 뒤에 둔다
PAGES: tuple[tuple[str, Callable[[], None]], ...] = (
    ("조작키와 목표", _draw_controls),
    ("아이템", _draw_items),
    *(
        (f"방해꾼 {number}", partial(_draw_obstacles, entries))
        for number, entries in enumerate(help_data.OBSTACLE_PAGES, start=1)
    ),
)
