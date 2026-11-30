"""가짜 골인(Stage 3): 화장실 문 앞에 닿으면 청소 중임이 드러나고, 옆의 셔터가 열린다.

플레이어가 stage.fake_goal.x에 처음 닿으면 플레이어를 잠깐 세우고, 문 앞에 청소부를 세워 말을
걸게 한다. SHUTTER_DELAY초 뒤에는 화면을 흔들며 셔터를 열고(지도를 바꾸는 일은 넘겨받은 함수가
한다) 먼지를 피운 다음 HUD의 목표를 진짜 골인으로 바꾼다. 한 번 끝나면 월드에서 빠진다.
"""

from collections.abc import Callable

import config
import game_framework
import game_world
import resource
import sound
from cleaner import Cleaner
from game_object import Billboard, GameObject
from hud import Hud
from obstacle import PLAYER_OBSTACLE
from player import Player
from resource import SpriteLookup
from stage import Stage

DUST_SHEET = "fx_dust"


class FakeGoal(GameObject):
    def __init__(
        self,
        stage: Stage,
        player: Player,
        hud: Hud,
        open_shutter: Callable[[], None],
        sprite_lookup: SpriteLookup = resource.get_sprite,
    ) -> None:
        if stage.fake_goal is None:
            raise ValueError(f"가짜 골인이 없는 스테이지입니다: {stage.number}")
        self.player = player
        self._spec = stage.fake_goal
        self._goal_x = stage.goal_x  # 셔터가 열린 뒤의 진짜 목표
        self._hud = hud
        self._open_shutter = open_shutter
        self._dust = sprite_lookup(DUST_SHEET)
        self._since: float | None = None  # 문 앞에 닿은 뒤 흐른 시간(초). 닿기 전에는 None
        self._dust_board: Billboard | None = None  # 셔터가 열리면 생긴다

    # ------------------------------------------------------------ 사건
    def step(self, dt: float) -> None:
        if self._since is None:
            if self.player.x >= self._spec.x:
                self._reveal()
            return
        self._since += dt
        if self._since < config.SHUTTER_DELAY:
            return
        if self._dust_board is None:
            self._open()
        elif self._since >= config.SHUTTER_DELAY + config.FAKE_DUST_TIME:
            game_world.remove_object(self)

    def _reveal(self) -> None:
        """청소 중임이 드러난다: 플레이어가 멈추고, 청소부가 문 앞을 막아서며 말을 건다."""
        self._since = 0.0
        self.player.stun(config.FAKE_GOAL_STUN)
        door_x, door_y = self._spec.door
        cleaner = Cleaner(
            door_x - config.FAKE_CLEANER_DIST, door_y + 0.5, self.player
        )
        game_world.add_object(cleaner, game_world.LAYER_OBSTACLE)
        game_world.add_collision_pair(PLAYER_OBSTACLE, None, cleaner)
        cleaner.say(config.FAKE_GOAL_SPEECH_TEXT, config.FAKE_GOAL_SPEECH_TIME)
        self._hud.npcs = (cleaner, *self._hud.npcs)  # 맨 앞이라 이 대사가 먼저 뜬다
        sound.play_sfx(sound.WARNING)

    def _open(self) -> None:
        """셔터를 연다: 화면이 흔들리고 먼지가 일며, 목표가 진짜 골인으로 바뀐다."""
        self.player.shake(config.SHUTTER_SHAKE)
        self._open_shutter()
        shutter = self._spec.shutter
        x = shutter.x0 - config.FAKE_DUST_DIST
        y = (shutter.y0 + shutter.y1) / 2
        self._dust_board = Billboard(
            self._dust,
            0,
            x,
            y,
            self.player.stage.grid.floor_at(x, y),  # 열린 지도의 바닥 높이
            config.FAKE_DUST_HEIGHT,
        )
        self._hud.show_goal(self._goal_x)

    def update(self) -> None:
        self.step(game_framework.frame_time)

    # ------------------------------------------------------------ 그리기
    def get_billboard(self) -> Billboard | None:
        if self._since is None or self._dust_board is None:
            return None
        frame = int((self._since - config.SHUTTER_DELAY) / config.FX_FRAME_PERIOD)
        return self._dust_board._replace(frame=frame % self._dust.frames)
