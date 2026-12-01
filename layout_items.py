"""아이템(숨 돌리기·껌·지름길)을 판마다 새 자리에 놓는다.

개수·종류·높이·차례는 배치표 그대로이고 자리만 바뀐다. 새 자리는 원래 자리에서 앞뒤로
LAYOUT_ITEM_SCATTER(m) 안에서 뽑으며, 아래를 모두 지켜야 한다. LAYOUT_TRIES번을 뽑아도 못
찾으면 배치표의 원래 자리에 그대로 둔다.

- 평평한 바닥 위: 벽·계단·밀어 주는 구역에서 LAYOUT_ITEM_WALL_MARGIN 이상 떨어진다.
- 방해꾼·개찰구·기둥·바닥 장식·다른 아이템에서 정해진 거리 이상 떨어진다.
- 원래 자리에서 곧게 걸어갈 수 있다: 사이에 벽이 없고 개찰구를 넘지 않는다. 그래서 갈림길 중
  한쪽에 있던 아이템은 그쪽에 남는다 (스테이지 4의 두 줄, 스테이지 5의 공사장).

지름길은 줍는 자리와 내려놓는 자리가 한 쌍이라 더 조심한다.
- 옆 통로로 이어지는 지름길(스테이지 2)과 계단 위에 놓인 지름길(스테이지 4)은 옮기지 않는다.
- 나머지는 LAYOUT_SHORTCUT_SCATTER(m)만 옮긴다. 건너뛰는 방해꾼이 배치표와 같아야 하고, 내려놓는
  자리는 평평한 바닥이며 방해꾼에게서 LAYOUT_LANDING_GAP 이상 (원래 자리가 더 가까웠으면 그만큼만)
  떨어져야 한다.
"""

import dataclasses
import math
import random
from collections.abc import Sequence
from typing import NamedTuple

import config
import layout_space
import spawner
import stage_data
from layout_space import Keepout, Spot
from stage import ItemSpec, Stage


# ---------------------------------------------------------------- 공개
def item_spot(spec: ItemSpec, stage: Stage) -> Spot:
    """아이템이 실제로 놓이는 (x, y). y가 None인 지름길은 spawner가 정하는 자리다."""
    if spec.y is None:
        return spec.x, spawner.shortcut_spot(spec, stage)[0]
    return spec.x, spec.y


def place_items(stage: Stage, rng: random.Random) -> tuple[ItemSpec, ...]:
    """모든 아이템의 새 자리 (배치표와 같은 차례). 앞에서부터 하나씩 놓는다.

    아직 놓지 않은 아이템은 원래 자리에 있다고 보고 거리를 잰다.
    """
    placed: list[ItemSpec] = []
    for index, spec in enumerate(stage.items):
        others = [*placed, *stage.items[index + 1 :]]
        placed.append(_move_item(stage, spec, others, rng))
    return tuple(placed)


# ---------------------------------------------------------------- 비워 둘 자리
def _fixed_keepouts(
    stage: Stage, obstacle_gap: float, body_radius: float
) -> list[Keepout]:
    """방해꾼·개찰구·기둥·바닥 장식에서 비워 둘 자리 (아이템끼리는 따로 잰다).

    body_radius는 놓을 것의 반지름이라, 기둥·벤치의 몸과 겹치지 않게 하는 데 쓴다.
    """
    gate_gap = config.LAYOUT_ITEM_GATE_GAP
    return [
        *(Keepout(box, obstacle_gap) for box in layout_space.obstacle_boxes(stage)),
        *(Keepout(box, gate_gap) for box in layout_space.gate_boxes(stage)),
        *layout_space.prop_keepouts(stage, body_radius),
        *layout_space.deco_keepouts(stage),
    ]


def _pickup_keepouts(stage: Stage, others: Sequence[ItemSpec]) -> list[Keepout]:
    """아이템을 줍는 자리에서 비워 둘 자리: 고정된 것들과 다른 아이템."""
    keepouts = _fixed_keepouts(
        stage, config.LAYOUT_ITEM_OBSTACLE_GAP, config.ITEM_RADIUS
    )
    for other in others:
        x, y = item_spot(other, stage)
        spot = layout_space.point(x, y)
        keepouts.append(Keepout(spot, config.LAYOUT_ITEM_SPACING))
    return keepouts


# ---------------------------------------------------------------- 아이템 하나
def _move_item(
    stage: Stage, spec: ItemSpec, others: Sequence[ItemSpec], rng: random.Random
) -> ItemSpec:
    """아이템 하나의 새 자리. 못 구하거나 옮기지 않는 것이면 spec 그대로."""
    if spec.kind != stage_data.SHORTCUT:
        return _move_pickup(stage, spec, others, rng)
    if _is_anchored(stage, spec):
        return spec
    return _move_shortcut(stage, spec, others, rng)


def _is_anchored(stage: Stage, spec: ItemSpec) -> bool:
    """옮기지 않는 지름길인가: 옆 통로 입구에 있거나, 자리를 직접 적었거나, 계단 위에 있다."""
    if stage.side_passage is not None or spec.y is not None:
        return True
    return stage.grid.is_stairs(*item_spot(spec, stage))


# ---------------------------------------------------------------- 숨 돌리기·껌
def _move_pickup(
    stage: Stage, spec: ItemSpec, others: Sequence[ItemSpec], rng: random.Random
) -> ItemSpec:
    """숨 돌리기·껌 하나의 새 자리. 못 구하면 원래 자리."""
    if spec.y is None:  # 배치표 오류다. 그대로 두면 spawner가 알려 준다
        return spec
    origin = (spec.x, spec.y)
    keepouts = _pickup_keepouts(stage, others)
    limits = layout_space.scatter_range(stage, spec.x, config.LAYOUT_ITEM_SCATTER)
    for _ in range(config.LAYOUT_TRIES):
        spot = layout_space.draw_spot(
            stage, rng, limits, config.LAYOUT_ITEM_WALL_MARGIN
        )
        if spot is not None and _is_valid_pickup(stage, origin, spot, keepouts):
            return dataclasses.replace(spec, x=spot[0], y=spot[1])
    return spec


def _is_valid_pickup(
    stage: Stage, origin: Spot, spot: Spot, keepouts: Sequence[Keepout]
) -> bool:
    """spot에 숨 돌리기·껌을 놓아도 되는가. 계산이 싼 검사부터 한다."""
    x, y = spot
    if not layout_space.is_clear(layout_space.point(x, y), keepouts):
        return False
    if layout_space.crosses_gate(stage, origin[0], x):
        return False
    if not layout_space.footprint_open(
        stage.grid, x, y, config.LAYOUT_ITEM_WALL_MARGIN
    ):
        return False
    return layout_space.line_clear(stage.grid, origin, spot, config.LAYOUT_LINE_STEP)


# ---------------------------------------------------------------- 지름길
class _ShortcutRules(NamedTuple):
    """지름길 하나의 새 자리가 지켜야 할 것. 원래 자리에서 한 번만 계산한다."""

    origin: Spot  # 원래 줍는 자리
    skipped: frozenset[int]  # 원래 건너뛰는 방해꾼 (stage.obstacles의 번호)
    pickup_keepouts: tuple[Keepout, ...]  # 줍는 자리에서 비워 둘 자리
    landing_keepouts: tuple[Keepout, ...]  # 내려놓는 자리에서 비워 둘 자리


def _skipped(stage: Stage, pickup_x: float, landing_x: float) -> frozenset[int]:
    """줍는 자리와 내려놓는 자리 사이에 끼어 건너뛰게 되는 방해꾼의 번호들."""
    return frozenset(
        index
        for index, spec in enumerate(stage.obstacles)
        if pickup_x < spec.x < landing_x
    )


def _nearest_obstacle(stage: Stage, spot: Spot) -> float:
    """spot에서 가장 가까운 방해꾼까지의 거리(m). 방해꾼이 없으면 무한대."""
    target = layout_space.point(*spot)
    boxes = layout_space.obstacle_boxes(stage)
    return min((layout_space.distance(target, box) for box in boxes), default=math.inf)


def _shortcut_rules(
    stage: Stage, spec: ItemSpec, others: Sequence[ItemSpec]
) -> _ShortcutRules:
    """원래 자리의 지름길 spec에서 새 자리가 지켜야 할 규칙을 뽑는다."""
    origin = item_spot(spec, stage)
    landing = spawner.shortcut_spot(spec, stage)[1]
    landing_gap = min(config.LAYOUT_LANDING_GAP, _nearest_obstacle(stage, landing))
    return _ShortcutRules(
        origin=origin,
        skipped=_skipped(stage, spec.x, landing[0]),
        pickup_keepouts=tuple(_pickup_keepouts(stage, others)),
        landing_keepouts=tuple(
            _fixed_keepouts(stage, landing_gap, config.PLAYER_RADIUS)
        ),
    )


def _move_shortcut(
    stage: Stage, spec: ItemSpec, others: Sequence[ItemSpec], rng: random.Random
) -> ItemSpec:
    """지름길의 새 자리: x만 조금 옮기고, 줍는 y는 통로 가운데(None)로 둔다. 못 구하면 원래 자리."""
    low, high = layout_space.scatter_range(
        stage, spec.x, config.LAYOUT_SHORTCUT_SCATTER
    )
    if low >= high:
        return spec
    rules = _shortcut_rules(stage, spec, others)
    for _ in range(config.LAYOUT_TRIES):
        candidate = dataclasses.replace(spec, x=rng.uniform(low, high))
        if _is_valid_shortcut(stage, rules, candidate):
            return candidate
    return spec


def _is_valid_shortcut(stage: Stage, rules: _ShortcutRules, spec: ItemSpec) -> bool:
    """x를 옮긴 지름길 spec의 줍는 자리·내려놓는 자리가 모두 괜찮은가."""
    y, landing = spawner.shortcut_spot(spec, stage)
    pickup = (spec.x, y)
    if not layout_space.is_clear(layout_space.point(*pickup), rules.pickup_keepouts):
        return False
    if not layout_space.is_clear(layout_space.point(*landing), rules.landing_keepouts):
        return False
    if layout_space.crosses_gate(stage, spec.x, landing[0]):
        return False
    if _skipped(stage, spec.x, landing[0]) != rules.skipped:
        return False
    margin = config.LAYOUT_ITEM_WALL_MARGIN
    for spot in (pickup, landing):
        if not layout_space.footprint_open(stage.grid, *spot, margin):
            return False
    step = config.LAYOUT_LINE_STEP
    return layout_space.line_clear(stage.grid, rules.origin, pickup, step)
