"""스테이지 선택 화면: 가로로 놓인 카드 다섯 장에서 할 스테이지를 고른다.

카드에는 번호, 이름, 게이지 상승률, 최고 기록(걸린 시간·게이지)을 보여 준다.
앞 스테이지를 깨지 않은 카드는 잠겨 있다 (Stage 1은 늘 열려 있다). 열 때마다 저장 파일을 다시 읽는다.

←→ 고르기, SPACE 시작 (잠긴 카드는 아무 일도 없다), ESC → 타이틀, 창 닫기 → 종료.
Stage 1은 이번 실행에서 인트로를 아직 못 봤으면 인트로부터 시작한다.
"""

from pico2d import (
    SDL_KEYDOWN,
    SDL_QUIT,
    SDLK_ESCAPE,
    SDLK_LEFT,
    SDLK_RIGHT,
    SDLK_SPACE,
    Event,
    clear_canvas,
    get_events,
    update_canvas,
)

import config
import game_framework
import gfx
import intro_mode  # 순환 import지만 서로를 호출 시점에 모듈 속성으로만 쓰므로 안전하다
import play_mode  # 위와 같은 이유로 안전하다
import progress
import stage_data
import text
import title_mode  # 위와 같은 이유로 안전하다
from util import clamp

CENTER_X = config.SCREEN_W // 2
HEADLINE = "스테이지 선택"
HINT_TEXT = "←→ 고르기 / SPACE 시작 / ESC 타이틀"
BEST_LABEL = "최고 기록"
NO_RECORD_TEXT = "기록 없음"
LOCKED_TEXT = "잠김"
NUMBERS = tuple(sorted(stage_data.STAGES))  # 카드 순서

saved = progress.Progress()  # init()에서 저장 파일로 채운다
selected = progress.FIRST_STAGE  # 고른 카드의 스테이지 번호
requested: int | None = None  # 다음 init()에서 고를 카드


def prepare(number: int) -> None:
    """다음에 이 화면을 열 때 number번 카드를 골라 둔다. 부르지 않으면 열린 마지막 카드다."""
    global requested
    requested = number


def latest_unlocked(record: progress.Progress) -> int:
    return max(number for number in NUMBERS if record.is_unlocked(number))


def init() -> None:
    global saved, selected, requested
    saved = progress.load()
    selected = latest_unlocked(saved) if requested is None else requested
    requested = None


def finish() -> None:
    pass


def pause() -> None:
    pass


def resume() -> None:
    pass


def move(step: int) -> None:
    """고른 카드를 step칸 옮긴다. 양 끝에서는 멈춘다."""
    global selected
    index = NUMBERS.index(selected) + step
    selected = NUMBERS[int(clamp(0, index, len(NUMBERS) - 1))]


def start_selected() -> None:
    """고른 스테이지를 시작한다. 잠긴 카드면 아무 일도 없다."""
    if not saved.is_unlocked(selected):
        return
    play_mode.prepare_stage(selected)
    if selected == progress.FIRST_STAGE and not intro_mode.intro_seen:
        game_framework.change_mode(intro_mode)
    else:
        game_framework.change_mode(play_mode)


def handle_event(event: Event) -> None:
    if event.type == SDL_QUIT:
        game_framework.quit()
    elif event.type != SDL_KEYDOWN:
        return
    elif event.key == SDLK_ESCAPE:
        game_framework.change_mode(title_mode)
    elif event.key == SDLK_SPACE:
        start_selected()
    elif event.key in (SDLK_LEFT, SDLK_RIGHT):
        move(-1 if event.key == SDLK_LEFT else 1)


def handle_events() -> None:
    for event in get_events():
        handle_event(event)


def update() -> None:
    """움직이는 것이 없다."""


def card_left(index: int) -> int:
    """왼쪽에서 index번째 카드의 왼쪽 끝 x. 카드 줄 전체가 화면 가운데에 놓인다."""
    step = config.SELECT_CARD_W + config.SELECT_CARD_GAP
    row_width = step * len(NUMBERS) - config.SELECT_CARD_GAP
    return (config.SCREEN_W - row_width) // 2 + step * index


def best_text(record: progress.Record | None) -> str:
    if record is None:
        return NO_RECORD_TEXT
    return f"{record.seconds:.1f}초 · {int(record.gauge)}%"  # 결과 화면처럼 버림


def card_rows(number: int, unlocked: bool) -> list[tuple[str, int, int]]:
    """카드에 적는 줄들: (글자, 윗변에서 내려온 거리, 글자 크기)."""
    data = stage_data.get_stage_data(number)
    size = config.SELECT_TEXT_SIZE
    rows = [
        (f"STAGE {number}", config.SELECT_NUMBER_DROP, config.SELECT_NUMBER_SIZE),
        (data["name"], config.SELECT_NAME_DROP, size),
        (f"상승률 {data['base_rate']:.1f}%/초", config.SELECT_RATE_DROP, size),
    ]
    if not unlocked:
        return rows + [(LOCKED_TEXT, config.SELECT_BEST_DROP, size)]
    return rows + [
        (BEST_LABEL, config.SELECT_BEST_LABEL_DROP, size),
        (best_text(saved.best.get(number)), config.SELECT_BEST_DROP, size),
    ]


def draw_card(index: int, number: int) -> None:
    left, bottom = card_left(index), config.SELECT_CARD_BOTTOM
    right, top = left + config.SELECT_CARD_W, bottom + config.SELECT_CARD_H
    if number == selected:
        edge = config.SELECT_BORDER_PX
        gfx.fill_box(
            left - edge,
            bottom - edge,
            right + edge,
            top + edge,
            config.SELECT_ACCENT_COLOR,
        )
    unlocked = saved.is_unlocked(number)
    face = config.SELECT_CARD_COLOR if unlocked else config.SELECT_LOCKED_COLOR
    ink = config.SELECT_CARD_INK if unlocked else config.SELECT_LOCKED_INK
    gfx.fill_box(left, bottom, right, top, face)
    middle = left + config.SELECT_CARD_W // 2
    for string, drop, size in card_rows(number, unlocked):
        text.draw(string, middle, top - drop, size=size, color=ink, align="center")


def draw() -> None:
    clear_canvas()
    gfx.fill_screen(config.TITLE_BG_COLOR)
    text.draw(
        HEADLINE,
        CENTER_X,
        config.SELECT_HEADLINE_Y,
        size=config.SELECT_HEADLINE_SIZE,
        color=config.SELECT_ACCENT_COLOR,
        bold=True,
        align="center",
    )
    for index, number in enumerate(NUMBERS):
        draw_card(index, number)
    text.draw(
        HINT_TEXT,
        CENTER_X,
        config.SELECT_HINT_Y,
        size=config.SELECT_TEXT_SIZE,
        color=config.SELECT_HINT_COLOR,
        align="center",
    )
    update_canvas()
