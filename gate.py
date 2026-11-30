"""개찰구: 통로를 가로질러 선 문. 칸마다 열려 있거나 닫혀 있다.

통로 폭을 GateSpec.lanes칸으로 똑같이 나눠, 칸마다 그림 한 장(빌보드)을 세운다.
열린 칸은 그냥 지나간다. 닫힌 칸은 낮은 가로막(GateSpec.height)이라 벽처럼 막지만
(밀려 나올 뿐 넘어지지도 멈추지도 않는다), 그 위로 뛰어 넘으면 곧장 지나간다.

그림은 한 장에 두 상태가 나란히 들어 있다: 왼쪽 반이 닫힌 칸, 오른쪽 반이 열린 칸.
manifest에는 이 그림이 한 칸(384x144)으로 적혀 있어 두 칸으로 다시 잘라 쓴다 (make_sheet).

닫힌 칸의 몸은 칸 한가운데를 따라 뻗은 막대다. 충돌은 원기둥만 다루므로, 플레이어에게서
가장 가까운 막대 위의 점을 원기둥 하나로 내줘서 (get_bb) 어느 쪽에서 다가가도 같게 막는다.
"""

import config
import resource
from game_object import Billboard, Cylinder, GameObject
from player import Player
from resource import Sprite, SpriteLookup
from util import clamp

PLAYER_GATE = "player:gate"  # 충돌 그룹: 왼쪽은 플레이어, 오른쪽은 닫힌 개찰구 칸들
SPRITE_NAME = "prop_gate_front"
CLOSED_FRAME = 0  # 시트의 왼쪽 반
OPEN_FRAME = 1  # 시트의 오른쪽 반


def make_sheet(lookup: SpriteLookup = resource.get_sprite) -> Sprite:
    """개찰구 그림을 닫힌 칸·열린 칸 두 칸짜리 시트로 잘라 돌려준다.

    시트 전체 폭을 GATE_FRAMES등분해 쓴다. manifest가 나중에 두 칸(192x144)으로 고쳐져도
    같은 값이 나오므로 그대로 동작한다.
    """
    info = lookup(SPRITE_NAME).info
    frame_w = info.frame_w * info.frames // config.GATE_FRAMES
    sheet = Sprite(info._replace(frame_w=frame_w, frames=config.GATE_FRAMES))
    sheet.load()  # 첫 그리기에서 끊기지 않게 지금 불러 둔다
    return sheet


class GateLane(GameObject):
    """개찰구 한 칸. 닫힌 칸은 플레이어를 막는 낮은 가로막이고, 열린 칸은 그림일 뿐이다."""

    def __init__(
        self,
        sheet: Sprite,
        x: float,
        y0: float,
        y1: float,
        is_open: bool,
        height: float,
        player: Player,
    ) -> None:
        """칸은 x 위치의 [y0, y1)을 덮는다. height는 닫힌 가로막의 높이(m)."""
        self.sheet = sheet
        self.x = float(x)
        self.y0 = float(y0)
        self.y1 = float(y1)
        self.is_open = is_open
        self.height = float(height)
        self.player = player
        # 그림 한 칸이 칸 하나를 꽉 채우도록 칸 폭에 그림 폭을 맞춘다
        self._world_h = (self.y1 - self.y0) * sheet.frame_h / sheet.frame_w
        # 막대의 양 끝: 둥근 끝이 칸 밖(이웃한 열린 칸)으로 삐져나가지 않게 반지름만큼 들인다
        inset = min(config.GATE_RADIUS, (self.y1 - self.y0) / 2)
        self._bar_y0 = self.y0 + inset
        self._bar_y1 = self.y1 - inset

    @property
    def center_y(self) -> float:
        return (self.y0 + self.y1) / 2

    def floor_z(self) -> float:
        """칸이 서 있는 바닥 높이(m). 그림과 가로막은 여기서부터 선다."""
        return self.player.stage.grid.floor_at(self.x, self.center_y)

    def get_billboard(self) -> Billboard:
        frame = OPEN_FRAME if self.is_open else CLOSED_FRAME
        return Billboard(
            self.sheet, frame, self.x, self.center_y, self.floor_z(), self._world_h
        )

    def _nearest_point(self) -> tuple[float, float]:
        """플레이어에게서 가장 가까운 막대 위의 점."""
        return self.x, clamp(self._bar_y0, self.player.y, self._bar_y1)

    def get_bb(self) -> Cylinder | None:
        if self.is_open:
            return None
        x, y = self._nearest_point()
        bottom = self.floor_z()
        return (x, y, config.GATE_RADIUS, bottom, bottom + self.height)

    def handle_collision(self, group: str, other: GameObject) -> None:
        if group != PLAYER_GATE or other is not self.player:
            return
        x, y = self._nearest_point()
        self.player.stand_clear_of(x, y, config.GATE_RADIUS + config.PLAYER_RADIUS)
