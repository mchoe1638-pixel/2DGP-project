"""지형 장치의 원본 데이터를 지도 재료로 바꾼다.

에스컬레이터·무빙워크(ramps, floor_zones), 통로 안벽(blocks), 막다른 골목(dead_ends),
끝벽 조각이 없는 스테이지의 골인 벽, 가짜 골인(fake_goal)이 여기에 속한다.
"""

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import config
import stage_data
from map_grid import (
    ESCALATOR_KINDS,
    ZONE_MOVING,
    Block,
    Cell,
    FloorArea,
    PushZone,
    Segment,
)

SIDES = (stage_data.SIDE_LEFT, stage_data.SIDE_RIGHT)


@dataclass(frozen=True)
class DeadEnd:
    """막다른 골목: 통로 옆으로 파고든 바닥과, 안쪽 끝벽 가운데의 표지 칸."""

    floor: FloorArea
    sign_cell: Cell
    sign_texture: str


@dataclass(frozen=True)
class FakeGoalSpec:
    """가짜 골인: 플레이어가 x에 닿으면 door가 청소 중임이 드러나고 shutter 칸이 열린다."""

    x: float
    door: Cell
    shutter: Block


def segment_for(x: float, segments: Sequence[Segment]) -> Segment:
    """x를 덮는 통로 구간. 없으면 ValueError."""
    for segment in segments:
        if segment.contains_x(x):
            return segment
    raise ValueError(f"x = {x} 위치를 덮는 통로 구간이 없습니다.")


def wall_row(segment: Segment, side: str) -> int:
    """구간의 왼벽(y1 줄) 또는 오른벽(y0 - 1 줄)의 y."""
    if side not in SIDES:
        raise ValueError(f"벽 방향은 {SIDES} 중 하나여야 합니다: {side}")
    return segment.y1 if side == stage_data.SIDE_LEFT else segment.y0 - 1


def push_zones(
    ramps: Sequence[Sequence[Any]], floor_zones: Sequence[Sequence[Any]]
) -> tuple[PushZone, ...]:
    """에스컬레이터(ramps)와 무빙워크(floor_zones) 줄 (kind, x0, x1, y0, y1, push)."""
    zones = [_zone(row, ESCALATOR_KINDS) for row in ramps]
    zones += [_zone(row, (ZONE_MOVING,)) for row in floor_zones]
    return tuple(zones)


def _zone(row: Sequence[Any], kinds: Sequence[str]) -> PushZone:
    kind, x0, x1, y0, y1, push = row
    if kind not in kinds:
        raise ValueError(f"이 자리에 쓸 수 없는 구역 종류: {kind} (가능: {kinds})")
    return PushZone(kind, int(x0), int(x1), int(y0), int(y1), float(push))


def blocks(rows: Sequence[Sequence[Any]]) -> tuple[Block, ...]:
    """통로 안벽 줄 (x0, x1, y0, y1, 텍스처)."""
    return tuple(
        Block(int(x0), int(x1), int(y0), int(y1), str(texture))
        for x0, x1, y0, y1, texture in rows
    )


def dead_end(raw: Mapping[str, Any], segments: Sequence[Segment]) -> DeadEnd:
    """막다른 골목 {x0, x1, side, depth, sign}: side 벽 줄부터 바깥으로 depth칸 판다."""
    x0, x1, depth = int(raw["x0"]), int(raw["x1"]), int(raw["depth"])
    near = wall_row(segment_for(x0, segments), raw["side"])
    step = 1 if raw["side"] == stage_data.SIDE_LEFT else -1
    first, last = sorted((near, near + step * (depth - 1)))
    sign_cell = ((x0 + x1) // 2, near + step * depth)
    return DeadEnd(FloorArea(x0, x1, first, last + 1), sign_cell, str(raw["sign"]))


def goal_wall_cells(segments: Sequence[Segment]) -> dict[Cell, str]:
    """끝벽 조각이 없는 스테이지의 골인 벽: 끝벽 칸과 마지막 몇 m의 양옆 벽이 화장실 타일이다."""
    last = segments[-1]
    cells = {(last.x1, y): stage_data.TEX_WC_TILE for y in range(last.y0, last.y1)}
    for x in range(last.x1 - config.GOAL_WALL_SIDE_LENGTH, last.x1):
        cells[(x, last.y1)] = stage_data.TEX_WC_TILE
        cells[(x, last.y0 - 1)] = stage_data.TEX_WC_TILE
    return cells


def fake_goal(raw: Mapping[str, Any] | None) -> FakeGoalSpec | None:
    """가짜 골인 {x, door, shutter: {x, y0, y1}}. 없으면 None."""
    if raw is None:
        return None
    shutter = raw["shutter"]
    x = int(shutter["x"])
    block = Block(
        x, x + 1, int(shutter["y0"]), int(shutter["y1"]), stage_data.TEX_SHUTTER
    )
    door_x, door_y = raw["door"]
    return FakeGoalSpec(float(raw["x"]), (int(door_x), int(door_y)), block)


def fake_goal_cells(
    spec: FakeGoalSpec, segments: Sequence[Segment]
) -> dict[Cell, str]:
    """청소 중인 문 칸과, 그 문이 있는 끝벽의 나머지 칸 (셔터 칸은 셔터가 덮는다)."""
    door_x = spec.door[0]
    host = next((segment for segment in segments if segment.x1 == door_x), None)
    if host is None:
        raise ValueError(f"가짜 골인 문 앞에서 끝나는 통로가 없습니다: x = {door_x}")
    cells = {
        (door_x, y): stage_data.TEX_WC_TILE
        for y in range(host.y0, host.y1)
        if not _covers(spec.shutter, door_x, y)
    }
    cells[spec.door] = stage_data.TEX_DOOR_WC_CLEANING
    return cells


def _covers(block: Block, x: int, y: int) -> bool:
    return block.x0 <= x < block.x1 and block.y0 <= y < block.y1
