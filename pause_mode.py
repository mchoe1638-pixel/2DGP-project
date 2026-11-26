"""일시정지 화면: 멈춘 플레이 화면을 어둡게 덮고 안내 글자를 띄운다.

play_mode 위에 쌓여(push_mode) 도는 동안에는 play_mode의 update가 불리지 않아서 월드·시간·게이지·
심장박동이 모두 멈춘다 (배경음만 그대로 흐른다). 화면은 play_mode가 같은 장면을 매 프레임 다시 그려
깔아 주고, 그 위에 이 모드가 어둠과 글자를 얹는다.

ESC → 이어서 하기, Q → 타이틀, 창 닫기 → 종료.
마우스는 push_mode가 play_mode.pause()를 부를 때 풀리고, 이어서 하면 play_mode.resume()이 다시 잡는다.
"""

from pico2d import (
    SDL_KEYDOWN,
    SDL_QUIT,
    SDLK_ESCAPE,
    Event,
    SDLK_q,
    clear_canvas,
    get_events,
    update_canvas,
)

import config
import fade
import game_framework
import play_mode  # 순환 import지만 서로를 호출 시점에 모듈 속성으로만 쓰므로 안전하다
import text
import title_mode  # 위와 같은 이유로 안전하다


def init() -> None:
    """쌓일 때 할 일이 없다 (마우스는 play_mode.pause()가 이미 풀어 두었다)."""


def finish() -> None:
    """내려갈 때 할 일이 없다 (마우스는 play_mode가 이어서 하기·타이틀로 가기에서 알아서 챙긴다)."""


def pause() -> None:
    """이 위에 다른 모드가 쌓이는 일은 없다."""


def resume() -> None:
    """이 위에 다른 모드가 쌓이는 일은 없다."""


def leave_for_title() -> None:
    """일시정지를 내리고 플레이 모드도 끝내며 타이틀로 간다.

    change_mode는 맨 위 하나만 내리므로, 먼저 일시정지를 내려 play_mode.finish()가 불리게 한다.
    """
    game_framework.pop_mode()
    game_framework.change_mode(title_mode)


def handle_event(event: Event) -> None:
    if event.type == SDL_QUIT:
        game_framework.quit()
    elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
        game_framework.pop_mode()
    elif event.type == SDL_KEYDOWN and event.key == SDLK_q:
        leave_for_title()


def handle_events() -> None:
    depth = len(game_framework.stack)
    for event in get_events():
        handle_event(event)
        if len(game_framework.stack) != depth:
            # 나갔다: 이 모드는 더 이상 스택에 없으니 남은 입력은 버린다
            # (ESC·Q를 연달아 받아도 한 번만 나간다)
            return


def update() -> None:
    """멈춘 동안에는 아무것도 흐르지 않는다."""


def draw() -> None:
    clear_canvas()
    play_mode.draw_scene()
    fade.to_black(config.PAUSE_DIM_ALPHA)
    text.draw(
        config.PAUSE_TEXT,
        config.SCREEN_W // 2,
        config.SCREEN_H // 2,
        size=config.PAUSE_TEXT_SIZE,
        color=config.PAUSE_TEXT_COLOR,
        bold=True,
        align="center",
    )
    update_canvas()
