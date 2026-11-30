"""엔딩 화면: 마지막 스테이지를 깬 결과에서 SPACE를 누르면 노란 화면에 한 줄을 보여 준다.

SPACE·ESC → 타이틀, 창 닫기 → 종료. 결과 화면처럼 처음 잠깐은 키를 받지 않는다.
"""

from pico2d import (
    SDL_KEYDOWN,
    SDL_QUIT,
    SDLK_ESCAPE,
    SDLK_SPACE,
    Event,
    clear_canvas,
    get_events,
    update_canvas,
)

import config
import game_framework
import gfx
import text
import title_mode  # 순환 import지만 서로를 호출 시점에 모듈 속성으로만 쓰므로 안전하다

ENDING_TEXT = "모든 화장실 정복"

elapsed = 0.0  # 이 화면이 뜬 뒤 흐른 시간(초)


def init() -> None:
    global elapsed
    elapsed = 0.0


def finish() -> None:
    pass


def pause() -> None:
    pass


def resume() -> None:
    pass


def handle_event(event: Event) -> None:
    if event.type == SDL_QUIT:
        game_framework.quit()
    elif event.type != SDL_KEYDOWN or elapsed < config.RESULT_INPUT_GUARD:
        return
    elif event.key in (SDLK_SPACE, SDLK_ESCAPE):
        game_framework.change_mode(title_mode)


def handle_events() -> None:
    for event in get_events():
        handle_event(event)


def update() -> None:
    global elapsed
    elapsed += game_framework.frame_time


def draw() -> None:
    clear_canvas()
    gfx.fill_screen(config.RESULT_CLEAR_BG_COLOR)
    text.draw(
        ENDING_TEXT,
        config.SCREEN_W // 2,
        config.SCREEN_H // 2,
        size=config.ENDING_TEXT_SIZE,
        color=config.TITLE_BG_COLOR,
        bold=True,
        align="center",
    )
    update_canvas()
