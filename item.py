"""아이템 3종: 심호흡·껌·지름길.

월드에 서 있는 빌보드로, 위아래로 살짝 둥둥 뜬다. 닿으면 한 번만 효과를 내고 월드에서 사라진다.
효과의 내용만 종류마다 다르다 (collect).

충돌 몸체는 반지름 ITEM_RADIUS의 원기둥이다. 바닥 가까이 놓인 아이템(floor)은 바닥에서 천장까지라
걸어가도, 뛰어 지나가도 먹는다. 높이 뜬 아이템(high)은 원기둥이 ITEM_HIGH_REACH_Z에서 시작해서,
점프해 발이 HIGH_ITEM_NEED_Z보다 높이 떠야 머리가 닿는다.
"""

import math
from collections.abc import Callable

import config
import game_framework
import game_world
import resource
import sound
from game_object import Billboard, Cylinder, GameObject, natural_height
from player import Player
from resource import SpriteLookup

PLAYER_ITEM = "player:item"  # 충돌 그룹: 왼쪽은 플레이어, 오른쪽은 아이템들
# 지름길이 플레이어를 (x, y)로 보내는 일. 하얀 번쩍임과 함께 하는 일은 부르는 쪽(play_mode)이 맡는다
Warp = Callable[[float, float], None]


def bob_offset(elapsed: float) -> float:
    """둥둥 뜨는 높이(m, 0 ~ 2*폭). 가장 낮을 때가 배치표에 적은 높이다."""
    phase = elapsed / config.ITEM_BOB_PERIOD * math.tau
    return config.ITEM_BOB_AMPLITUDE * (1.0 - math.cos(phase))


class Item(GameObject):
    sheet = ""  # 종류마다 정하는 스프라이트 시트 이름
    sfx = ""  # 종류마다 정하는, 주웠을 때의 효과음 이름

    def __init__(
        self,
        x: float,
        y: float,
        high: bool,
        player: Player,
        sprite_lookup: SpriteLookup = resource.get_sprite,
    ) -> None:
        """(x, y)는 그림 아래 가운데. high가 참이면 점프해야 닿는 높이에 뜬다."""
        self.x = float(x)
        self.y = float(y)
        self.player = player
        self.frame = 0.0
        self._body = sprite_lookup(self.sheet)
        # 그림 아래끝이 둥둥 뜨는 가장 낮은 높이와, 충돌 원기둥이 시작하는 높이 (둘 다 m)
        self._float_z = config.HIGH_ITEM_Z if high else 0.0
        self._reach_z = config.ITEM_HIGH_REACH_Z if high else 0.0
        self._elapsed = 0.0

    # ------------------------------------------------------------ 게임 오브젝트
    def update(self) -> None:
        dt = game_framework.frame_time
        self._elapsed += dt
        self.frame = self._body.next_frame(self.frame, dt)

    def floor_z(self) -> float:
        """아이템이 선 칸의 바닥 높이(m). 그림과 충돌 원기둥의 높이는 여기서부터 잰다."""
        return self.player.stage.grid.floor_at(self.x, self.y)

    def get_bb(self) -> Cylinder:
        floor = self.floor_z()
        bottom = floor + self._reach_z
        return (self.x, self.y, config.ITEM_RADIUS, bottom, floor + config.WALL_HEIGHT)

    def get_billboard(self) -> Billboard:
        return Billboard(
            self._body,
            int(self.frame),
            self.x,
            self.y,
            self.floor_z() + self._float_z + bob_offset(self._elapsed),
            natural_height(self._body),
        )

    def handle_collision(self, group: str, other: GameObject) -> None:
        if group != PLAYER_ITEM or other is not self.player:
            return
        sound.play_sfx(self.sfx)
        self.collect()
        game_world.remove_object(self)

    # ------------------------------------------------------------ 효과
    def collect(self) -> None:
        """플레이어가 주웠을 때의 효과. 종류마다 덮어쓴다."""


class Breath(Item):
    """심호흡: 게이지를 덜어 낸다."""

    sheet = "item_breath"
    sfx = sound.ITEM_BREATH

    def collect(self) -> None:
        self.player.gauge.add(-config.ITEM_BREATH_GAUGE_DROP)


class Gum(Item):
    """껌: 잠깐 게이지 상승을 붙잡는다."""

    sheet = "item_gum"
    sfx = sound.ITEM_GUM

    def collect(self) -> None:
        self.player.gauge.freeze(config.ITEM_GUM_FREEZE_TIME)


class Shortcut(Item):
    """지름길: 먹으면 화면이 하얗게 번쩍이는 사이 샛길 끝으로 순간이동한다."""

    sheet = "item_shortcut"
    sfx = sound.ITEM_SHORTCUT

    def __init__(
        self,
        x: float,
        y: float,
        high: bool,
        player: Player,
        destination: tuple[float, float],
        warp: Warp,
        sprite_lookup: SpriteLookup = resource.get_sprite,
    ) -> None:
        """destination은 플레이어를 내려놓을 (x, y). warp가 거기로 보내는 일을 한다."""
        super().__init__(x, y, high, player, sprite_lookup)
        self.destination = destination
        self._warp = warp

    def collect(self) -> None:
        self._warp(*self.destination)
