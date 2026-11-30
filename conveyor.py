"""에스컬레이터·무빙워크 안내 방송.

내 발로 ESC_ANNOUNCE_SPEED보다 빨리 새 칸에 들어서면 그 줄의 안내 문구를 알려 준다. 같은 줄에서는 한 번만
알려 주고, 벌칙은 없다. 가만히 서서 실려 가기만 하면(v = 0) 알리지 않는다.
"""

import config
from map_grid import ZONE_MOVING, Cell, MapGrid, PushZone


class Announcer:
    """플레이어가 밟는 칸을 지켜보다가 안내할 글을 고른다."""

    def __init__(self) -> None:
        self._cell: Cell | None = None  # 마지막으로 밟은 칸
        self._announced: frozenset[PushZone] = frozenset()  # 이미 안내한 줄

    def check(self, grid: MapGrid, x: float, y: float, speed: float) -> str | None:
        """(x, y)를 속력 speed(m/s)로 밟았을 때 띄울 안내 글. 띄울 것이 없으면 None."""
        cell = (int(x), int(y))
        if cell == self._cell:
            return None
        self._cell = cell
        zone = grid.zone_at(x, y)
        if zone is None or zone.push == 0.0 or zone in self._announced:
            return None
        if speed <= config.ESC_ANNOUNCE_SPEED:
            return None
        self._announced = self._announced | {zone}
        if zone.kind == ZONE_MOVING:
            return config.MOVING_ANNOUNCE_TEXT
        return config.ESC_ANNOUNCE_TEXT
