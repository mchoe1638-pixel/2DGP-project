"""스테이지: 원본 데이터(stage_data.py)를 격자 지도와 배치표로 바꾼다.

- 통로 구간은 map_grid.Segment로, 옆 통로·막다른 골목은 구간 밖에 더 뚫는 바닥으로 바꿔 지도를 만든다.
- 에스컬레이터·무빙워크·통로 안벽·막다른 골목·골인 벽·가짜 골인의 변환은 terrain.py가 맡는다.
- 기둥은 바닥 칸을 벽으로, 벽 무늬·끝벽·표지판 칸과 골인 문 칸은 그 벽 칸의 텍스처를 바꾼다.
- 장애물·행인·승강장 기둥·벤치·아이템·장식·개찰구는 배치표(frozen dataclass)로 남긴다.
  실제 오브젝트는 플레이 모드가 만든다.
- 가짜 골인이 있으면 셔터가 닫힌 지도(grid)와 열린 지도(shutter_open_grid)를 함께 만든다.

Stage는 만든 뒤 바뀌지 않는다. 같은 번호로 다시 만들면 같은 스테이지가 나온다.
"""

from collections.abc import Collection, Mapping, Sequence
from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any

import config
import stage_data
import terrain
from map_grid import (
    ZONE_ESC_STOP,
    Cell,
    FloorArea,
    MapGrid,
    PushZone,
    Segment,
    build_grid,
)

OBSTACLE_KINDS = (
    stage_data.TOURIST,
    stage_data.FLYER,
    stage_data.BOSS,
    stage_data.CROWD,
    stage_data.FRIEND,
    stage_data.STAFF,
    stage_data.COWORKER,
    stage_data.HELP_SEEKER,
    stage_data.PHONE_WALKER,
    stage_data.CART_GRANNY,
    stage_data.ESC_STANDER,
)
ITEM_KINDS = (stage_data.BREATH, stage_data.GUM, stage_data.SHORTCUT)
ITEM_HEIGHTS = (stage_data.ITEM_FLOOR, stage_data.ITEM_HIGH)


# ---------------------------------------------------------------- 배치표
@dataclass(frozen=True)
class ObstacleSpec:
    """장애물 한 줄. 인파는 y가 None이고 count가 사람 수다.

    y_range는 인파가 막는 y 범위(None이면 통로 폭 전체), options는 종류별 추가 값(역무원의 보는 방향).
    """

    kind: str
    x: float
    y: float | None
    count: int = 1
    y_range: tuple[float, float] | None = None
    options: Mapping[str, float] = field(
        default_factory=lambda: MappingProxyType({}), hash=False
    )


@dataclass(frozen=True)
class PedestrianSpec:
    """행인 한 줄: name 종류가 (x, y)에서 걷기 시작해 +x 쪽으로 걸어간다."""

    name: str
    x: float
    y: float


@dataclass(frozen=True)
class PropSpec:
    """몸으로 막는 장식 한 줄: name 그림(기둥·벤치)이 (x, y)에 서 있다."""

    name: str
    x: float
    y: float


@dataclass(frozen=True)
class ItemSpec:
    """아이템 한 줄. y가 None이면 지름길을 옆 통로 입구(없으면 통로 가운데)에 둔다.

    height는 ITEM_FLOOR / ITEM_HIGH.
    """

    kind: str
    x: float
    y: float | None
    height: str


@dataclass(frozen=True)
class SidePassage:
    """본 통로 옆으로 뚫린 통로. [x0, x1) × [y0, y1)가 바닥이다."""

    x0: int
    x1: int
    y0: int
    y1: int
    side: str  # SIDE_LEFT / SIDE_RIGHT

    @property
    def center_y(self) -> float:
        return (self.y0 + self.y1) / 2

    @property
    def exit_point(self) -> tuple[float, float]:
        """지름길이 내려놓는 자리: 샛길 끝(x1)에서 SHORTCUT_LANDING_MARGIN 안쪽의 한가운데."""
        return (self.x1 - config.SHORTCUT_LANDING_MARGIN, self.center_y)

    @property
    def floor(self) -> FloorArea:
        return FloorArea(self.x0, self.x1, self.y0, self.y1)


@dataclass(frozen=True)
class GateSpec:
    """개찰구: x 위치에 통로 폭을 lanes칸으로 나눈 문. open_lanes 번째 칸만 열려 있다."""

    x: float
    lanes: int
    open_lanes: tuple[int, ...]
    height: float  # 닫힌 칸 가로막의 높이(m)


@dataclass(frozen=True)
class DecoSpec:
    """장식 한 줄: sprite 그림을 x 위치의 place(벽 쪽)에 붙인다."""

    sprite: str
    x: float
    place: str


@dataclass(frozen=True)
class StandingDecoSpec:
    """바닥에 세우는 장식 한 줄: sprite 그림이 (x, y)에 선다. 몸이 없어 지나갈 수 있다."""

    sprite: str
    x: float
    y: float


@dataclass(frozen=True)
class Stage:
    number: int
    length: float  # 스테이지 전체 길이(m)
    goal_x: float  # 플레이어 x가 이 값 이상이면 골인
    player_start: tuple[float, float, float]  # x, y, yaw
    base_rate: float  # 게이지가 오르는 기본 속도(%/s)
    grid: MapGrid
    segments: tuple[Segment, ...]
    side_passage: SidePassage | None
    gates: tuple[GateSpec, ...]
    goal_door: Cell
    obstacles: tuple[ObstacleSpec, ...]
    props: tuple[PropSpec, ...]
    pedestrians: tuple[PedestrianSpec, ...]
    items: tuple[ItemSpec, ...]
    deco: tuple[DecoSpec, ...]
    standing_deco: tuple[StandingDecoSpec, ...]
    fake_goal: terrain.FakeGoalSpec | None
    shutter_open_grid: MapGrid | None  # 가짜 골인 뒤에 바꿔 끼울 지도

    def segment_at(self, x: float) -> Segment:
        """x 위치를 덮는 통로 구간. 구간 밖이면 가장 가까운 끝 구간."""
        for segment in self.segments:
            if segment.contains_x(x):
                return segment
        return self.segments[0] if x < self.segments[0].x0 else self.segments[-1]


# ---------------------------------------------------------------- 만들기
def build_stage(number: int) -> Stage:
    """number번 스테이지를 만든다. 데이터가 없으면 KeyError, 데이터가 잘못됐으면 ValueError."""
    data = stage_data.get_stage_data(number)
    segments = tuple(Segment(*row) for row in data["segments"])
    if not segments:
        raise ValueError(f"스테이지 {number}에 통로 구간이 없습니다.")
    side_passage = _side_passage(data.get("side_passage"), segments)
    fake = terrain.fake_goal(data.get("fake_goal"))
    zones = terrain.push_zones(data.get("ramps", ()), data.get("floor_zones", ()))
    grid, open_grid = _grids(data, segments, side_passage, fake, zones)
    start_x, start_y, start_yaw = data["player_start"]
    if grid.is_wall(int(start_x), int(start_y)):
        raise ValueError(f"스테이지 {number}의 시작 위치가 벽 안입니다.")
    return Stage(
        number=number,
        length=float(data["length"]),
        goal_x=float(data["goal_x"]),
        player_start=(float(start_x), float(start_y), float(start_yaw)),
        base_rate=float(data["base_rate"]),
        grid=grid,
        segments=segments,
        side_passage=side_passage,
        gates=_gates(data.get("gates")),
        goal_door=_cell(data["goal_door"]),
        obstacles=tuple(_obstacle(row) for row in data.get("obstacles", ())),
        props=_props(data.get("props", ()), grid),
        pedestrians=_pedestrians(data.get("pedestrians", ()), grid),
        items=tuple(_item(row) for row in data.get("items", ())),
        deco=tuple(DecoSpec(*row) for row in data.get("deco", ())),
        standing_deco=_standing_deco(zones, fake),
        fake_goal=fake,
        shutter_open_grid=open_grid,
    )


def _cell(raw: Sequence[int]) -> Cell:
    x, y = raw
    return (int(x), int(y))


def _grids(
    data: Mapping[str, Any],
    segments: tuple[Segment, ...],
    side_passage: SidePassage | None,
    fake: terrain.FakeGoalSpec | None,
    zones: tuple[PushZone, ...],
) -> tuple[MapGrid, MapGrid | None]:
    """스테이지 지도. 가짜 골인이 있으면 (셔터가 닫힌 지도, 열린 지도), 없으면 (지도, None)."""
    dead_ends = tuple(
        terrain.dead_end(raw, segments) for raw in data.get("dead_ends", ())
    )
    extra_floors = [dead_end.floor for dead_end in dead_ends]
    if side_passage is not None:
        extra_floors.append(side_passage.floor)
    pillars = [_cell(raw) for raw in data.get("pillars", ())]
    overrides = _overrides(data, segments, dead_ends, fake)
    shared = (segments, extra_floors, pillars, overrides)
    blocks = terrain.blocks(data.get("blocks", ()))
    if fake is None:
        return build_grid(*shared, blocks=blocks, zones=zones), None
    closed = build_grid(*shared, blocks=(*blocks, fake.shutter), zones=zones)
    return closed, build_grid(*shared, blocks=blocks, zones=zones)


def _overrides(
    data: Mapping[str, Any],
    segments: Sequence[Segment],
    dead_ends: Sequence[terrain.DeadEnd],
    fake: terrain.FakeGoalSpec | None,
) -> dict[Cell, str]:
    """벽 칸 텍스처 덮어쓰기. 나중 것이 이긴다.

    벽 무늬 → 끝벽(없으면 자동 골인 벽) → 표지판 → 막다른 골목 표지 → 가짜 골인 → 골인 문.
    """
    cells = _run_cells(data.get("wall_runs", ()), segments)
    end_wall = data.get("end_wall")
    if end_wall is None:
        cells.update(terrain.goal_wall_cells(segments))
    else:
        cells.update(_end_wall_cells(end_wall, segments))
    cells.update(_sign_cells(data.get("wall_signs", ()), segments))
    cells.update((end.sign_cell, end.sign_texture) for end in dead_ends)
    if fake is not None:
        cells.update(terrain.fake_goal_cells(fake, segments))
    cells[_cell(data["goal_door"])] = stage_data.TEX_DOOR_WC
    return cells


def _standing_deco(
    zones: Sequence[PushZone], fake: terrain.FakeGoalSpec | None
) -> tuple[StandingDecoSpec, ...]:
    """멈춘 에스컬레이터 입구의 가림막과, 가짜 골인 문 앞의 청소 안내판."""
    specs = [
        StandingDecoSpec(
            stage_data.PROP_ESC_CLOSED,
            zone.x0 + config.ESC_CLOSED_PROP_OFFSET,
            (zone.y0 + zone.y1) / 2,
        )
        for zone in zones
        if zone.kind == ZONE_ESC_STOP
    ]
    if fake is not None:
        door_x, door_y = fake.door
        sign_x = door_x - config.FAKE_SIGN_DIST
        sign = StandingDecoSpec(stage_data.PROP_CLEANING_SIGN, sign_x, door_y + 0.5)
        specs.append(sign)
    return tuple(specs)


def _side_passage(
    raw: Mapping[str, Any] | None, segments: Sequence[Segment]
) -> SidePassage | None:
    """옆 통로: 본 통로의 벽 줄부터 바깥으로 width칸."""
    if raw is None:
        return None
    side = raw["y_side"]
    x0, x1, width = int(raw["x0"]), int(raw["x1"]), int(raw["width"])
    near = terrain.wall_row(terrain.segment_for(x0, segments), side)
    if side == stage_data.SIDE_LEFT:
        return SidePassage(x0, x1, near, near + width, side)
    return SidePassage(x0, x1, near + 1 - width, near + 1, side)


def _sign_cells(
    rows: Sequence[tuple[int, str]], segments: Sequence[Segment]
) -> dict[Cell, str]:
    """표지판 자리 (x, 왼쪽/오른쪽) → 그 x 구간의 왼벽(y1 줄)·오른벽(y0 - 1 줄) 칸."""
    cells: dict[Cell, str] = {}
    for x, side in rows:
        row = terrain.wall_row(terrain.segment_for(x, segments), side)
        cells[(int(x), row)] = stage_data.TEX_WALL_SIGN_WC
    return cells


def _run_cells(
    rows: Sequence[tuple[str, int, int, Sequence[str]]], segments: Sequence[Segment]
) -> dict[Cell, str]:
    """벽 무늬 (방향, x0, x1, 무늬) → [x0, x1) 칸의 벽 칸마다 깔 텍스처. 무늬는 x0 칸부터 되풀이한다."""
    cells: dict[Cell, str] = {}
    for side, x0, x1, pattern in rows:
        if not pattern:
            raise ValueError(f"벽 무늬가 비어 있습니다: x = {x0} ~ {x1}")
        for x in range(int(x0), int(x1)):
            row = terrain.wall_row(terrain.segment_for(x, segments), side)
            cells[(x, row)] = pattern[(x - int(x0)) % len(pattern)]
    return cells


def _end_wall_cells(
    textures: Sequence[str], segments: Sequence[Segment]
) -> dict[Cell, str]:
    """끝벽(마지막 구간의 x1 줄) 조각 → 칸. 조각은 보이는 대로 왼쪽부터이고 +y가 왼쪽이다."""
    if not textures:
        return {}
    last = segments[-1]
    width = last.y1 - last.y0
    if len(textures) != width:
        raise ValueError(
            f"끝벽 조각은 통로 폭과 같은 {width}개여야 합니다: {len(textures)}개"
        )
    return {
        (last.x1, last.y1 - 1 - index): texture
        for index, texture in enumerate(textures)
    }


def _gates(
    raw: Mapping[str, Any] | Sequence[Mapping[str, Any]] | None
) -> tuple[GateSpec, ...]:
    """개찰구 목록. 없으면 빈 튜플이고, 하나만 적은 dict는 한 개짜리 목록으로 본다."""
    if raw is None:
        return ()
    rows = (raw,) if isinstance(raw, Mapping) else raw
    return tuple(_gate(row) for row in rows)


def _gate(raw: Mapping[str, Any]) -> GateSpec:
    lanes = int(raw["lanes"])
    open_lanes = tuple(int(lane) for lane in raw["open_lanes"])
    if any(not 0 <= lane < lanes for lane in open_lanes):
        raise ValueError(f"열린 개찰구 칸 번호는 0 ~ {lanes - 1}이어야 합니다: {open_lanes}")
    return GateSpec(float(raw["x"]), lanes, open_lanes, float(raw["height"]))


def _obstacle(row: Sequence[Any]) -> ObstacleSpec:
    """장애물 줄 (종류, x, y, 추가 값). 인파의 y는 (y0, y1) 또는 None이고 추가 값은 사람 수다."""
    kind, x, y, *rest = row
    if kind not in OBSTACLE_KINDS:
        raise ValueError(f"알 수 없는 장애물: {kind}")
    if kind == stage_data.CROWD:
        y_range = None if y is None else (float(y[0]), float(y[1]))
        count = int(rest[0]) if rest else 1
        return ObstacleSpec(kind, float(x), None, count, y_range)
    if y is None:
        raise ValueError(f"장애물 {kind}에는 y 자리가 필요합니다: x = {x}")
    options = MappingProxyType(dict(rest[0]) if rest else {})
    return ObstacleSpec(kind, float(x), float(y), options=options)


def _named_places(
    rows: Sequence[Sequence[Any]],
    grid: MapGrid,
    known: Collection[str],
    label: str,
) -> list[tuple[str, float, float]]:
    """(이름, x, y) 줄을 검사해 돌려준다. 알 수 없는 이름이나 벽 안의 자리는 데이터 오류다."""
    places: list[tuple[str, float, float]] = []
    for name, x, y in rows:
        if name not in known:
            raise ValueError(f"알 수 없는 {label}: {name}")
        if grid.is_wall(int(x), int(y)):
            raise ValueError(f"{label} {name}의 자리가 벽 안입니다: x = {x}, y = {y}")
        places.append((name, float(x), float(y)))
    return places


def _pedestrians(
    rows: Sequence[Sequence[Any]], grid: MapGrid
) -> tuple[PedestrianSpec, ...]:
    """행인 배치표. 이름은 config.PEDESTRIAN_SPEEDS의 키여야 한다."""
    places = _named_places(rows, grid, config.PEDESTRIAN_SPEEDS, "행인")
    return tuple(PedestrianSpec(*place) for place in places)


def _props(rows: Sequence[Sequence[Any]], grid: MapGrid) -> tuple[PropSpec, ...]:
    """승강장 기둥·벤치 배치표. 이름은 config.SOLID_PROP_COLLIDERS의 키여야 한다."""
    places = _named_places(rows, grid, config.SOLID_PROP_COLLIDERS, "막는 장식")
    return tuple(PropSpec(*place) for place in places)


def _item(row: Sequence[Any]) -> ItemSpec:
    kind, x, y, height = row
    if kind not in ITEM_KINDS:
        raise ValueError(f"알 수 없는 아이템: {kind}")
    if height not in ITEM_HEIGHTS:
        raise ValueError(f"아이템 높이는 {ITEM_HEIGHTS} 중 하나여야 합니다: {height}")
    return ItemSpec(kind, float(x), None if y is None else float(y), height)
