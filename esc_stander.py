"""에스컬레이터에 서서 타는 사람.

자기 칸의 push로 실려 가고, 줄 끝에 닿으면 줄 처음으로 돌아간다. 플레이어가 줄 처음 가까이에
있으면 눈앞에서 사람이 나타나지 않도록 끝에서 기다린다. 폭 1m 줄을 몸으로 막아 앞지를 수 없다.
"""

import math
import random

import config
import resource
from obstacle import StandingNpc
from player import Player
from resource import SpriteLookup

# 폰 보는 직장인(commuter4)·장바구니 할머니(commuter5)와 헷갈리지 않는 그림만 쓴다
STANDER_SHEETS = ("npc_commuter1_front", "npc_commuter2_front", "npc_commuter3_front")


class EscStander(StandingNpc):
    def __init__(
        self,
        x: float,
        y: float,
        player: Player,
        sprite_lookup: SpriteLookup = resource.get_sprite,
    ) -> None:
        self.sheet = random.choice(STANDER_SHEETS)
        super().__init__(x, y, player, sprite_lookup)
        zone = self.grid.zone_at(self.x, self.y)
        if zone is None or zone.push == 0.0:
            raise ValueError(
                f"움직이는 에스컬레이터 칸이 아닙니다: ({self.x}, {self.y})"
            )
        self.push = zone.push
        low, high = float(zone.x0), float(zone.x1)
        self.start_x, self.end_x = (low, high) if self.push > 0.0 else (high, low)
        self._breath = 0.0  # 숨쉬기 애니메이션이 흐른 시간(초)

    def behave(self, dt: float) -> None:
        self._breath += dt
        moved = self.x + self.push * dt
        if (self.end_x - moved) * self.push > 0.0:
            self.x = moved
            return
        waiting = math.hypot(self.player.x - self.start_x, self.player.y - self.y)
        near = waiting <= config.ESC_STANDER_WAIT_DIST
        self.x = self.end_x if near else self.start_x

    def frame_index(self) -> int:
        half = config.ESC_STANDER_BREATH_PERIOD / 2.0
        return int(self._breath / half) % 2
