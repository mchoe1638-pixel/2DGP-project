"""청소부: 가짜 골인(Stage 3)에서 화장실 문 앞에 나타나 막아선다."""

import resource
from obstacle import StandingNpc
from player import Player
from resource import SpriteLookup


class Cleaner(StandingNpc):
    sheet = "npc_staff_front"  # 청소부 그림이 어디에도 없을 때 대신 쓰는 그림
    falls = False  # 부딪혀도 넘어지지 않고 막기만 한다

    def __init__(
        self,
        x: float,
        y: float,
        player: Player,
        sprite_lookup: SpriteLookup = resource.get_sprite,
    ) -> None:
        super().__init__(x, y, player, sprite_lookup)
        body = resource.find_new_sprite("npc_cleaner_front", frames=2)
        if body is not None:
            self._body = body

    def frame_index(self) -> int:
        return 1  # 손을 들어 막는 칸
