"""격자 지도: 벽 칸과 바닥 구역, 바닥 높이, 벽 충돌과 벽 미끄러짐.

월드는 위에서 내려다본 (x, y) 평면이다. 1칸 = 1m이고, 칸 (cx, cy)는 [cx, cx+1) × [cy, cy+1)를 덮는다.
칸마다 바닥이거나 벽이다. 벽 칸은 텍스처 이름을, 바닥 칸은 바닥 종류(보통·계단)와 높이(m)를 가진다.

지도는 통로 구간(Segment)들로 만든다.
- 구간의 [x0, x1) × [y0, y1)가 바닥이다. y1 줄이 왼벽, y0 - 1 줄이 오른벽이다 (+x를 볼 때 +y가 왼쪽).
- 바닥 높이는 구간의 h0·h1로 정한다. 보통 구간은 h0 == h1로 평평하고, 계단 구간은 x 방향 칸마다
  한 단씩 h0에서 h1로 오르내린다. 구간 밖에 더 뚫은 바닥(옆 통로)은 같은 x의 통로 높이를 따른다.
- 옆 칸으로는 바닥 높이 차가 STEP_MAX 이하일 때만 넘어간다. 그보다 크면 벽처럼 막는다.
- 벽 줄의 텍스처는 먼저 정한 구간이 이긴다. 바닥은 벽 텍스처로 덮지 않는다.
- 그 밖의 바닥 아닌 칸은 모두 기본 벽(tex_wall_tile)이다. 통로 폭이 바뀌는 곳의 벽이 저절로 채워진다.
- 기둥, 통로 안벽(Block: 칸막이·갈림길 가운데 벽·가림막), 표지판·문 칸 순서로 덮어쓴다.
- 태워 나르는 구역(PushZone: 에스컬레이터·무빙워크)의 바닥 칸은 +x 방향으로 push m/s를 더한다.
  움직이는 에스컬레이터 칸은 계단 규칙(감속·게이지·두 단 점프·구르기)에서 빠진다.

지도는 만든 뒤 바뀌지 않는다. 지도 밖은 모두 벽으로 본다.
"""

import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass

import config

FLOOR_NORMAL = "normal"
FLOOR_STAIRS = "stairs"
FLOOR_KINDS = (FLOOR_NORMAL, FLOOR_STAIRS)
ZONE_ESC_UP = "esc_up"  # +x로 태워 올리는 에스컬레이터
ZONE_ESC_DOWN = "esc_down"  # -x로 태워 내리는 에스컬레이터
ZONE_ESC_STOP = "esc_stop"  # 멈춰 선 에스컬레이터 (계단과 같다)
ZONE_MOVING = "moving"  # 무빙워크
ESCALATOR_KINDS = (ZONE_ESC_UP, ZONE_ESC_DOWN, ZONE_ESC_STOP)
ZONE_KINDS = (*ESCALATOR_KINDS, ZONE_MOVING)
DEFAULT_WALL = "tex_wall_tile"  # 어느 구간의 벽 줄도 아닌 벽 칸, 기둥
EMPTY = 0  # cells 값 0은 바닥, 1 이상은 textures[값 - 1] 텍스처의 벽
EPSILON = 1e-6  # 벽면에 딱 붙은 것은 겹친 것으로 보지 않는다

Cell = tuple[int, int]


# ---------------------------------------------------------------- 지도 재료
@dataclass(frozen=True)
class Segment:
    """통로 한 구간. [x0, x1) × [y0, y1)가 바닥이다."""

    x0: int
    x1: int
    y0: int
    y1: int
    left_texture: str  # y1 줄 벽
    right_texture: str  # y0 - 1 줄 벽
    floor: str = FLOOR_NORMAL
    h0: float = 0.0  # x0 쪽 바닥 높이(m)
    h1: float = 0.0  # x1 쪽 바닥 높이(m)

    def contains_x(self, x: float) -> bool:
        return self.x0 <= x < self.x1

    @property
    def uphill(self) -> int:
        """오르막 방향: 계단이 +x로 오르면 1, -x로 오르면 -1, 평평하면 0."""
        if self.floor != FLOOR_STAIRS or self.h0 == self.h1:
            return 0
        return 1 if self.h1 > self.h0 else -1

    def floor_height(self, cx: int) -> float:
        """x 방향 칸 cx의 바닥 높이(m). 계단은 칸 가운데 높이다 (한 칸이 한 단)."""
        if self.floor != FLOOR_STAIRS:
            return self.h0
        share = (cx - self.x0 + 0.5) / (self.x1 - self.x0)
        return self.h0 + (self.h1 - self.h0) * share


@dataclass(frozen=True)
class FloorArea:
    """구간 밖에 더 뚫는 바닥 (옆 통로 등). [x0, x1) × [y0, y1)."""

    x0: int
    x1: int
    y0: int
    y1: int
    floor: str = FLOOR_NORMAL


@dataclass(frozen=True)
class Block:
    """통로 안에 세우는 직사각형 벽 [x0, x1) × [y0, y1). 네 면 모두 texture."""

    x0: int
    x1: int
    y0: int
    y1: int
    texture: str


@dataclass(frozen=True)
class PushZone:
    """태워 나르는 바닥 한 줄 [x0, x1) × [y0, y1). push는 +x 방향 속도(m/s, 내려오면 음수)."""

    kind: str
    x0: int
    x1: int
    y0: int
    y1: int
    push: float

    @property
    def is_escalator(self) -> bool:
        return self.kind in ESCALATOR_KINDS


@dataclass(frozen=True)
class SlideResult:
    """move_and_slide 결과: 옮겨진 위치와, 축마다 벽에 막혔는지."""

    x: float
    y: float
    hit_x: bool
    hit_y: bool


# ---------------------------------------------------------------- 지도
@dataclass(frozen=True)
class MapGrid:
    """칸 배열. 칸 (cx, cy)의 값은 cells[(cy - y_min) * width + (cx - x_min)]에 있다."""

    x_min: int
    y_min: int
    width: int
    height: int
    cells: bytes  # EMPTY(바닥) 또는 텍스처 번호 + 1
    stairs: bytes  # 바닥 칸이 계단이면 1
    textures: tuple[str, ...]
    floor_h: tuple[float | None, ...]  # 칸의 바닥 높이(m). 벽 칸은 None
    column_h: tuple[float, ...]  # x 줄마다 통로 바닥 높이 (벽 칸 자리의 floor_at에 쓴다)
    column_uphill: tuple[int, ...]  # x 줄마다 계단의 오르막 방향 (Segment.uphill)
    column_top: tuple[float, ...]  # x 줄이 속한 구간의 가장 높은 바닥 (벽 위끝의 기준)
    zones: tuple[PushZone, ...]  # 태워 나르는 구역들
    zone_codes: bytes  # 칸이 속한 구역 번호 + 1 (구역이 아니면 0)

    # ------------------------------------------------------------ 칸 조회
    def _index(self, cx: int, cy: int) -> int:
        """칸의 배열 위치. 지도 밖이면 -1."""
        gx = cx - self.x_min
        gy = cy - self.y_min
        if 0 <= gx < self.width and 0 <= gy < self.height:
            return gy * self.width + gx
        return -1

    def is_wall(self, cx: int, cy: int) -> bool:
        index = self._index(cx, cy)
        return index < 0 or self.cells[index] != EMPTY

    def texture_at(self, cx: int, cy: int) -> str | None:
        """벽 칸의 텍스처 이름. 바닥이면 None, 지도 밖이면 기본 벽."""
        index = self._index(cx, cy)
        if index < 0:
            return DEFAULT_WALL
        code = self.cells[index]
        return None if code == EMPTY else self.textures[code - 1]

    def code_of(self, texture: str) -> int:
        """텍스처 이름의 칸 값 (그리는 쪽이 칸 값으로 텍스처를 찾을 때 쓴다)."""
        return self.textures.index(texture) + 1

    def is_stairs(self, x: float, y: float) -> bool:
        """월드 위치 (x, y)가 계단 바닥 위인지."""
        index = self._index(math.floor(x), math.floor(y))
        return index >= 0 and self.stairs[index] == 1

    def stair_dir_at(self, x: float, y: float) -> tuple[float, float] | None:
        """계단 칸이면 오르막 방향 단위벡터 (+x 또는 -x), 아니면 None.

        움직이는 에스컬레이터 칸은 계단으로 치지 않는다 (멈춘 에스컬레이터는 계단이다).
        """
        if not self.is_stairs(x, y) or self.push_at(x, y) != (0.0, 0.0):
            return None
        sign = self.column_uphill[math.floor(x) - self.x_min]
        return (float(sign), 0.0) if sign else None

    def zone_at(self, x: float, y: float) -> PushZone | None:
        """월드 위치 (x, y)의 칸이 속한 태워 나르는 구역. 아니면 None."""
        index = self._index(math.floor(x), math.floor(y))
        if index < 0 or self.zone_codes[index] == 0:
            return None
        return self.zones[self.zone_codes[index] - 1]

    def push_at(self, x: float, y: float) -> tuple[float, float]:
        """에스컬레이터·무빙워크 칸이 태워 나르는 속도(m/s). 아니면 (0, 0)."""
        zone = self.zone_at(x, y)
        return (0.0, 0.0) if zone is None else (zone.push, 0.0)

    def floor_at(self, x: float, y: float) -> float:
        """월드 위치 (x, y)의 바닥 높이(m). 벽 칸·지도 밖이면 그 x 줄 통로의 높이."""
        cx = math.floor(x)
        height = self._height(cx, math.floor(y))
        if height is not None:
            return height
        return self.column_h[min(max(cx - self.x_min, 0), self.width - 1)]

    def _height(self, cx: int, cy: int) -> float | None:
        """칸의 바닥 높이. 벽 칸·지도 밖이면 None."""
        index = self._index(cx, cy)
        return None if index < 0 else self.floor_h[index]

    # ------------------------------------------------------------ 이동
    def move_and_slide(
        self, x: float, y: float, dx: float, dy: float, radius: float
    ) -> SlideResult:
        """반지름 radius인 몸을 (dx, dy)만큼 옮긴다. 벽에 막힌 축만 멈추고 다른 축은 미끄러진다.

        바닥 높이 차가 STEP_MAX보다 큰 칸 경계도 벽처럼 막는다.
        x축과 y축을 따로 옮기고, 한 번에 COLLISION_SUBSTEP보다 길면 나눠 옮겨 벽을 뚫지 않는다.
        이미 벽과 겹쳐 있는 쪽은 막지 않는다 (밀려 들어간 경우에도 빠져나올 수 있게).
        """
        longest = max(abs(dx), abs(dy))
        steps = max(1, math.ceil(longest / config.COLLISION_SUBSTEP))
        step_x, step_y = dx / steps, dy / steps
        hit_x = hit_y = False
        for _ in range(steps):
            x, blocked = self._slide_x(x, y, step_x, radius)
            hit_x = hit_x or blocked
            y, blocked = self._slide_y(x, y, step_y, radius)
            hit_y = hit_y or blocked
        return SlideResult(x, y, hit_x, hit_y)

    def _slide_x(
        self, x: float, y: float, step: float, radius: float
    ) -> tuple[float, bool]:
        if step == 0.0:
            return x, False
        rows = _span(y, radius)
        edge = radius if step > 0 else -radius
        old_col = _edge_cell(x + edge, step)
        new_col = _edge_cell(x + step + edge, step)
        if new_col != old_col and any(
            self._blocks((old_col, row), (new_col, row)) for row in rows
        ):
            # 벽면에 딱 붙인다: 오른쪽으로 갔으면 벽 칸의 왼쪽 면, 왼쪽으로 갔으면 오른쪽 면
            return (new_col - radius if step > 0 else new_col + 1 + radius), True
        return x + step, False

    def _slide_y(
        self, x: float, y: float, step: float, radius: float
    ) -> tuple[float, bool]:
        if step == 0.0:
            return y, False
        cols = _span(x, radius)
        edge = radius if step > 0 else -radius
        old_row = _edge_cell(y + edge, step)
        new_row = _edge_cell(y + step + edge, step)
        if new_row != old_row and any(
            self._blocks((col, old_row), (col, new_row)) for col in cols
        ):
            return (new_row - radius if step > 0 else new_row + 1 + radius), True
        return y + step, False

    def _blocks(self, here: Cell, there: Cell) -> bool:
        """칸 here에서 옆 칸 there로 못 넘어가는지: 벽이거나 높이 차가 STEP_MAX를 넘는다."""
        if self.is_wall(*there):
            return True
        old, new = self._height(*here), self._height(*there)
        # 이미 벽과 겹쳐 있던 쪽(old가 None)은 높이를 따지지 않는다
        return old is not None and abs(new - old) > config.STEP_MAX


def _span(center: float, radius: float) -> range:
    """center ± radius 구간이 걸치는 칸 번호들 (면에 딱 붙은 칸은 빼고)."""
    return range(
        math.floor(center - radius + EPSILON), math.floor(center + radius - EPSILON) + 1
    )


def _edge_cell(edge: float, step: float) -> int:
    """앞쪽 가장자리가 들어가 있는 칸. 면에 딱 붙은 경우는 아직 들어가지 않은 것으로 본다."""
    if step > 0:
        return math.floor(edge - EPSILON)
    return math.floor(edge + EPSILON)


# ---------------------------------------------------------------- 지도 만들기
def build_grid(
    segments: Sequence[Segment],
    extra_floors: Iterable[FloorArea] = (),
    pillars: Iterable[Cell] = (),
    overrides: Mapping[Cell, str] | None = None,
    blocks: Iterable[Block] = (),
    zones: Sequence[PushZone] = (),
) -> MapGrid:
    """통로 구간들로 지도를 만든다.

    overrides는 {칸: 텍스처} (표지판·문), blocks는 통로 안벽, zones는 태워 나르는 구역이다.
    """
    floors = _collect_floors(segments, tuple(extra_floors))
    walls = _place_walls(segments, floors, pillars, blocks)
    walls.update(overrides or {})
    x_min = min(cx for cx, _ in floors) - 1
    y_min = min(cy for _, cy in floors) - 1
    width = max(cx for cx, _ in floors) + 2 - x_min
    height = max(cy for _, cy in floors) + 2 - y_min
    textures = _texture_list(walls.values())
    spots = [
        (gx + x_min, gy + y_min) for gy in range(height) for gx in range(width)
    ]  # 칸 배열 순서의 칸 좌표
    columns = range(x_min, x_min + width)
    return MapGrid(
        x_min,
        y_min,
        width,
        height,
        bytes(
            0 if cell in floors else textures.index(walls.get(cell, DEFAULT_WALL)) + 1
            for cell in spots
        ),
        bytes(cell in floors and floors[cell][0] == FLOOR_STAIRS for cell in spots),
        textures,
        tuple(floors[cell][1] if cell in floors else None for cell in spots),
        tuple(_column_height(segments, cx) for cx in columns),
        tuple(
            next((s.uphill for s in segments if s.contains_x(cx)), 0) for cx in columns
        ),
        tuple(_column_top(segments, cx) for cx in columns),
        tuple(zones),
        _zone_codes(zones, floors, spots),
    )


def _area_cells(area: Block | PushZone) -> list[Cell]:
    """직사각형 [x0, x1) × [y0, y1)가 덮는 칸들."""
    return [
        (cx, cy) for cx in range(area.x0, area.x1) for cy in range(area.y0, area.y1)
    ]


def _place_walls(
    segments: Sequence[Segment],
    floors: dict[Cell, tuple[str, float]],
    pillars: Iterable[Cell],
    blocks: Iterable[Block],
) -> dict[Cell, str]:
    """벽 칸의 텍스처. 기둥과 안벽 자리는 floors에서 바닥을 걷어 낸다."""
    walls = _wall_rows(segments, floors)
    solids = [(cell, DEFAULT_WALL) for cell in pillars]
    solids += [(cell, block.texture) for block in blocks for cell in _area_cells(block)]
    for cell, texture in solids:
        floors.pop(cell, None)
        walls[cell] = texture
    return walls


def _zone_codes(
    zones: Sequence[PushZone],
    floors: Mapping[Cell, object],
    spots: Sequence[Cell],
) -> bytes:
    """칸 배열 순서의 구역 번호 + 1 (구역이 아니면 0). 구역 칸은 모두 바닥이어야 한다."""
    numbers: dict[Cell, int] = {}
    for number, zone in enumerate(zones, start=1):
        if zone.kind not in ZONE_KINDS:
            raise ValueError(f"알 수 없는 태워 나르는 구역: {zone.kind}")
        for cell in _area_cells(zone):
            if cell not in floors:
                raise ValueError(f"{zone.kind} 구역에 바닥이 아닌 칸이 있습니다: {cell}")
            numbers[cell] = number
    return bytes(numbers.get(cell, 0) for cell in spots)


def _collect_floors(
    segments: Sequence[Segment], extra_floors: Sequence[FloorArea]
) -> dict[Cell, tuple[str, float]]:
    """{바닥 칸: (바닥 종류, 높이)}. 여러 구간이 겹치면 먼저 적은 쪽을 쓴다."""
    _check_areas(segments, extra_floors)
    floors: dict[Cell, tuple[str, float]] = {}
    for segment in segments:
        for cx in range(segment.x0, segment.x1):
            for cy in range(segment.y0, segment.y1):
                floors.setdefault((cx, cy), (segment.floor, segment.floor_height(cx)))
    for area in extra_floors:
        for cx in range(area.x0, area.x1):
            for cy in range(area.y0, area.y1):
                height = _column_height(segments, cx)
                floors.setdefault((cx, cy), (area.floor, height))
    if not floors:
        raise ValueError("바닥 칸이 하나도 없습니다.")
    return floors


def _check_areas(
    segments: Sequence[Segment], extra_floors: Sequence[FloorArea]
) -> None:
    for area in (*segments, *extra_floors):
        if area.floor not in FLOOR_KINDS:
            raise ValueError(f"알 수 없는 바닥 종류: {area.floor}")
    for segment in segments:
        if segment.floor == FLOOR_NORMAL and segment.h0 != segment.h1:
            raise ValueError(
                f"보통 구간은 h0과 h1이 같아야 합니다: x {segment.x0}~{segment.x1}"
            )


def _nearest_segment(segments: Sequence[Segment], cx: int) -> Segment:
    """x 칸 cx를 덮는 구간. 구간 밖(끝벽 너머)이면 가장 가까운 구간."""
    return min(segments, key=lambda s: max(s.x0 - cx, cx - s.x1 + 1, 0))


def _column_height(segments: Sequence[Segment], cx: int) -> float:
    """x 칸 줄의 통로 바닥 높이. 구간 밖(끝벽 너머)이면 가장 가까운 구간의 끝 칸 높이."""
    if not segments:
        return 0.0
    nearest = _nearest_segment(segments, cx)
    return nearest.floor_height(min(max(cx, nearest.x0), nearest.x1 - 1))


def _column_top(segments: Sequence[Segment], cx: int) -> float:
    """x 칸 줄이 속한 구간의 가장 높은 바닥: 계단은 위쪽 끝(h0·h1 중 큰 값), 평지는 그 높이."""
    if not segments:
        return 0.0
    nearest = _nearest_segment(segments, cx)
    return max(nearest.h0, nearest.h1)


def _wall_rows(
    segments: Sequence[Segment], floors: Mapping[Cell, object]
) -> dict[Cell, str]:
    """구간마다 왼벽(y1 줄)·오른벽(y0 - 1 줄) 텍스처를 정한다. 먼저 정한 쪽이 이기고, 바닥은 건너뛴다."""
    walls: dict[Cell, str] = {}
    for segment in segments:
        for cx in range(segment.x0, segment.x1):
            for cell, texture in (
                ((cx, segment.y1), segment.left_texture),
                ((cx, segment.y0 - 1), segment.right_texture),
            ):
                if cell not in floors:
                    walls.setdefault(cell, texture)
    return walls


def _texture_list(used: Iterable[str]) -> tuple[str, ...]:
    """칸 값으로 쓸 텍스처 목록 (기본 벽이 1번). 칸 값은 1바이트라 255개까지."""
    names = [DEFAULT_WALL]
    for name in used:
        if name not in names:
            names.append(name)
    if len(names) > 255:
        raise ValueError("벽 텍스처 종류가 너무 많습니다 (최대 255).")
    return tuple(names)
