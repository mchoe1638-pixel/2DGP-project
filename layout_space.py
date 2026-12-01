"""행인·아이템의 새 자리를 뽑고 가리는 데 쓰는 공간 계산.

방해꾼·개찰구·기둥 같은 것을 점이나 선분(Box)으로 보고, 새 자리가 그것들에서 충분히 떨어져
있는지, 그 자리가 벽·계단·밀어 주는 구역이 아닌 평평한 바닥인지를 가른다.
이 모듈에서 난수를 쓰는 곳은 draw_spot뿐이고, 부르는 쪽이 넘긴 random.Random으로만 뽑는다
(전역 random의 상태는 건드리지 않는다).
"""

import math
import random
from collections.abc import Iterable
from typing import NamedTuple

import config
from map_grid import MapGrid
from stage import Stage

Spot = tuple[float, float]  # 지도 위의 (x, y)


# ---------------------------------------------------------------- 상자와 비워 둘 자리
class Box(NamedTuple):
    """지도 위의 직사각형. 가로나 세로가 0이면 선분이고, 둘 다 0이면 점이다."""

    x0: float
    x1: float
    y0: float
    y1: float


class Keepout(NamedTuple):
    """어떤 자리가 box에서 gap(m)보다 가까우면 안 되는 구역."""

    box: Box
    gap: float


def point(x: float, y: float) -> Box:
    """점 하나."""
    return Box(x, x, y, y)


def distance(a: Box, b: Box) -> float:
    """두 상자 사이의 가장 짧은 거리(m). 겹치거나 맞닿으면 0이다."""
    gap_x = max(0.0, a.x0 - b.x1, b.x0 - a.x1)
    gap_y = max(0.0, a.y0 - b.y1, b.y0 - a.y1)
    return math.hypot(gap_x, gap_y)


def is_clear(subject: Box, keepouts: Iterable[Keepout]) -> bool:
    """subject가 비워 둘 자리 어느 것에도 gap보다 가까이 있지 않은가."""
    return all(distance(subject, spot.box) >= spot.gap for spot in keepouts)


# ---------------------------------------------------------------- 스테이지에서 읽는 자리
def obstacle_boxes(stage: Stage) -> list[Box]:
    """방해꾼이 서 있는 자리. 인파는 같은 x에 세로로 늘어서므로 세로 선분으로 본다."""
    boxes: list[Box] = []
    for spec in stage.obstacles:
        if spec.y is not None:
            boxes.append(point(spec.x, spec.y))
            continue
        segment = stage.segment_at(spec.x)
        low, high = spec.y_range or (segment.y0, segment.y1)
        boxes.append(Box(spec.x, spec.x, low, high))
    return boxes


def gate_boxes(stage: Stage) -> list[Box]:
    """개찰구 줄. 줄이 선 x에서 통로 폭 전체를 가로지르는 세로 선분이다."""
    boxes: list[Box] = []
    for gate in stage.gates:
        segment = stage.segment_at(gate.x)
        boxes.append(Box(gate.x, gate.x, segment.y0, segment.y1))
    return boxes


def prop_keepouts(stage: Stage, body_radius: float) -> list[Keepout]:
    """기둥·벤치에서 비워 둘 자리: 그 몸 반지름 + 새로 놓을 것의 반지름 + 여유."""
    return [
        Keepout(
            point(spec.x, spec.y),
            config.SOLID_PROP_COLLIDERS[spec.name][0]
            + body_radius
            + config.LAYOUT_PROP_MARGIN,
        )
        for spec in stage.props
    ]


def deco_keepouts(stage: Stage) -> list[Keepout]:
    """바닥에 세운 장식(가림막·안내판)에서 비워 둘 자리."""
    return [
        Keepout(point(spec.x, spec.y), config.LAYOUT_DECO_GAP)
        for spec in stage.standing_deco
    ]


def crosses_gate(stage: Stage, x_from: float, x_to: float) -> bool:
    """x_from과 x_to 사이에 개찰구 줄이 끼어 있는가 (한쪽에서 건너편으로 넘어가는가)."""
    low, high = sorted((x_from, x_to))
    return any(low < gate.x < high for gate in stage.gates)


# ---------------------------------------------------------------- 지도 위의 열린 자리
def is_open(grid: MapGrid, x: float, y: float) -> bool:
    """(x, y)가 벽도 계단도 밀어 주는 구역도 아닌 평평한 바닥인가 (지도 밖은 벽이다)."""
    if grid.is_wall(math.floor(x), math.floor(y)):
        return False
    return not grid.is_stairs(x, y) and grid.zone_at(x, y) is None


def footprint_open(grid: MapGrid, x: float, y: float, margin: float) -> bool:
    """(x, y)를 한가운데로 한 변 2 × margin짜리 정사각형 안이 모두 열린 바닥인가.

    가운데·가장자리·모서리 아홉 점을 살핀다. 점 사이가 margin이라서, margin이 1m 이하면
    한 칸(1m)짜리 벽이 점 사이로 빠져나가지 못한다.
    """
    offsets = (-margin, 0.0, margin)
    return all(is_open(grid, x + dx, y + dy) for dx in offsets for dy in offsets)


def lane_open(
    grid: MapGrid, x0: float, x1: float, y: float, half_width: float, step: float
) -> bool:
    """x0에서 x1까지 y 줄(양옆 half_width씩 포함)이 내내 열린 바닥인가. step마다 살핀다.

    x1 자리 자체는 살피지 않는다 (줄의 끝이 벽이나 계단 턱에 딱 맞는 것은 허용한다).
    """
    offsets = (-half_width, 0.0, half_width)
    count = int((x1 - x0) / step)
    return all(
        is_open(grid, x0 + index * step, y + dy)
        for index in range(count)
        for dy in offsets
    )


def line_clear(grid: MapGrid, start: Spot, end: Spot, step: float) -> bool:
    """start에서 end까지 곧게 이은 선이 벽(지도 밖 포함)을 지나지 않는가. step마다 살핀다."""
    count = max(1, math.ceil(math.dist(start, end) / step))
    for index in range(count + 1):
        ratio = index / count
        x = start[0] + (end[0] - start[0]) * ratio
        y = start[1] + (end[1] - start[1]) * ratio
        if grid.is_wall(math.floor(x), math.floor(y)):
            return False
    return True


# ---------------------------------------------------------------- 자리 뽑기
def scatter_range(stage: Stage, origin_x: float, scatter: float) -> tuple[float, float]:
    """원래 x에서 앞뒤로 scatter 안이면서, 출발·골인 가까이는 뺀 x의 범위.

    low가 high 이상이면 뽑을 수 있는 자리가 없다는 뜻이다.
    """
    low = max(origin_x - scatter, stage.player_start[0] + config.LAYOUT_START_GAP)
    high = min(origin_x + scatter, stage.goal_x - config.LAYOUT_GOAL_GAP)
    return low, high


def draw_spot(
    stage: Stage, rng: random.Random, limits: tuple[float, float], margin: float
) -> Spot | None:
    """limits 안의 x와, 그 x의 통로 폭에서 양옆 margin씩 뺀 안의 y를 뽑는다.

    뽑을 수 없으면(범위가 비었거나 통로가 너무 좁으면) None이다.
    """
    low, high = limits
    if low >= high:
        return None
    x = rng.uniform(low, high)
    segment = stage.segment_at(x)
    if segment.y1 - segment.y0 <= 2 * margin:
        return None
    return x, rng.uniform(segment.y0 + margin, segment.y1 - margin)
