"""제 볼일을 보는 사람: 도움을 청하는 사람·폰 보는 직장인·장바구니 할머니."""

import math
import random

import config
import resource
import sound
from obstacle import Npc
from player import Player
from resource import SpriteLookup
from util import clamp


class HelpSeeker(Npc):
    """도움을 청하는 사람: 벽가에 앉아 있고 길을 막지 않는다.

    곁(HELP_DIST)에서 HELP_STOP_TIME 동안 멈춰 서면 동전을 건네고 게이지가 내려간다 (한 번).
    그냥 지나쳐도 아무 일도 없다.
    """

    sheet = "npc_beggar_front"

    def __init__(
        self,
        x: float,
        y: float,
        player: Player,
        sprite_lookup: SpriteLookup = resource.get_sprite,
    ) -> None:
        super().__init__(x, y, player, sprite_lookup)
        self.given = False  # 동전을 건넸다
        self._asked = False  # 말을 걸었다
        self._still_time = 0.0  # 곁에서 멈춰 선 시간(초)

    def get_bb(self) -> None:
        return None

    def behave(self, dt: float) -> None:
        distance = self.distance_to_player()
        if not self._asked and distance <= config.HELP_SPEECH_DIST:
            self._asked = True
            self.say(config.HELP_SPEECH_TEXT, config.NPC_SPEECH_TIME)
        if self.given:
            return
        player = self.player
        stopped = (
            distance <= config.HELP_DIST
            and player.grounded
            and not player.is_stunned
            and player.speed < config.HELP_STILL_SPEED
        )
        self._still_time = self._still_time + dt if stopped else 0.0
        if self._still_time >= config.HELP_STOP_TIME:
            self.given = True
            player.gauge.add(-config.HELP_GAUGE_DROP)
            sound.play_sfx(sound.ITEM_BREATH)

    def frame_index(self) -> int:
        return 1 if self.given else 0


class PhoneWalker(Npc):
    """폰 보는 직장인: 앞을 안 보고 걷다가 갑자기 방향을 바꾼다. 부딪히면 잠깐 멈춘다."""

    sheet = "npc_commuter4_front"

    def __init__(
        self,
        x: float,
        y: float,
        player: Player,
        sprite_lookup: SpriteLookup = resource.get_sprite,
    ) -> None:
        super().__init__(x, y, player, sprite_lookup)
        self.heading = random.uniform(-math.pi, math.pi)  # 걷는 방향(rad)
        self._home = (self.x, self.y)
        self._since_turn = 0.0

    def affect(self, player: Player) -> None:
        player.stun(config.PHONE_STOP_TIME)
        self.say(config.PHONE_SPEECH_TEXT, config.PHONE_STOP_TIME)
        self.leave(config.PHONE_STOP_TIME)

    def behave(self, dt: float) -> None:
        self._since_turn += dt
        if self._since_turn >= config.PHONE_TURN_PERIOD:
            self._since_turn = 0.0
            self.heading = random.uniform(-math.pi, math.pi)
        home_x, home_y = self._home
        if math.hypot(self.x - home_x, self.y - home_y) > config.PHONE_ROAM_RADIUS:
            self.heading = math.atan2(home_y - self.y, home_x - self.x)
        step = config.PHONE_SPEED * dt
        moved = self._move(
            math.cos(self.heading) * step, math.sin(self.heading) * step
        )
        if moved.hit_x or moved.hit_y:
            self.heading = math.remainder(self.heading + math.pi, math.tau)

    def frame_index(self) -> int:
        return 0 if self.active else 1


class CartGranny(Npc):
    """장바구니 할머니: 수레까지 넓은 몸으로 좁은 통로를 막으며 앞뒤로 천천히 걷는다."""

    sheet = "npc_commuter5_front"
    radius = config.GRANNY_RADIUS

    def __init__(
        self,
        x: float,
        y: float,
        player: Player,
        sprite_lookup: SpriteLookup = resource.get_sprite,
    ) -> None:
        super().__init__(x, y, player, sprite_lookup)
        self._home_x = self.x
        self._side = -1.0  # 걷는 방향: -1은 플레이어가 오는 쪽(-x)

    def affect(self, player: Player) -> None:
        player.stun(config.GRANNY_STOP_TIME)
        self.say(config.GRANNY_SPEECH_TEXT, config.GRANNY_STOP_TIME)
        self.leave(config.GRANNY_STOP_TIME)

    def behave(self, dt: float) -> None:
        low = self._home_x - config.GRANNY_WALK_RANGE
        high = self._home_x + config.GRANNY_WALK_RANGE
        wanted = self.x + self._side * config.GRANNY_SPEED * dt
        reached = clamp(low, wanted, high)
        moved = self._move(reached - self.x, 0.0)
        if reached != wanted or moved.hit_x:  # 걷는 범위 끝이나 벽에 닿으면 돌아선다
            self._side = -self._side

    def frame_index(self) -> int:
        return 0 if self.active else 1
