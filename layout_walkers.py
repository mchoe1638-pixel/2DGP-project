"""행인을 판마다 새 자리에 세운다.

행인(Pedestrian)은 몸이 있어서 플레이어가 닿으면 잠깐 멈춘다 (넘어지지도 게이지가 오르지도
않는다). 방해꾼·개찰구는 그냥 지나친다. 아래 규칙은 보기에 어색하지 않게 하고, 행인이 괜히
길목을 막지 않게 하려는 것이다.

- 수와 이름은 배치표 그대로다. 이름만 섞어서 자리마다 다시 나눠 준다.
- 새 자리는 원래 자리에서 앞뒤로 LAYOUT_WALKER_SCATTER(m) 안에서 뽑는다. 행인은 그 자리에서
  PEDESTRIAN_WALK_DISTANCE(m)를 앞(+x)으로 걸으므로, 그 줄을 따라 본다.
- 엄격하게: 줄이 벽·계단·밀어 주는 구역을 지나지 않고, 개찰구·기둥·벤치·방해꾼·아이템에서
  떨어져 있으며, 다른 행인이 걷기 시작하는 자리와도 떨어져 있다.
- 못 찾으면 느슨하게 다시 뽑는다: 방해꾼·아이템·다른 행인과는 가까워도 되지만, 줄이 열린 바닥이고
  개찰구·기둥·벤치를 피하는 것은 그대로다. 그래도 못 찾으면 배치표의 원래 자리에 둔다.
"""

import dataclasses
import random
from collections.abc import Sequence
from typing import NamedTuple

import config
import layout_items
import layout_space
from layout_space import Box, Keepout, Spot
from stage import PedestrianSpec, Stage


class _Rules(NamedTuple):
    """행인을 세울 때 비워 둘 자리."""

    hard: tuple[Keepout, ...]  # 늘 지킨다: 개찰구·기둥·벤치
    strict: tuple[Keepout, ...]  # 처음에만 지킨다: 방해꾼·아이템


# ---------------------------------------------------------------- 공개
def place_walkers(stage: Stage, rng: random.Random) -> tuple[PedestrianSpec, ...]:
    """모든 행인의 새 자리 (배치표와 같은 수). 앞에서부터 하나씩 세운다.

    stage는 아이템이 이미 새 자리로 옮겨진 것이어야 한다 (행인이 아이템 위를 걷지 않게).
    """
    slots = stage.pedestrians
    if not slots:
        return ()
    names = [slot.name for slot in slots]
    rng.shuffle(names)
    rules = _Rules(
        hard=tuple(_hard_keepouts(stage)), strict=tuple(_strict_keepouts(stage))
    )
    placed: list[PedestrianSpec] = []
    for slot, name in zip(slots, names, strict=True):
        placed.append(_place_walker(stage, rng, rules, slot, name, placed))
    return tuple(placed)


# ---------------------------------------------------------------- 비워 둘 자리
def _hard_keepouts(stage: Stage) -> list[Keepout]:
    """늘 비워 둘 자리: 개찰구 줄, 기둥·벤치의 몸."""
    gate_gap = config.LAYOUT_WALKER_GATE_GAP
    keepouts = [Keepout(box, gate_gap) for box in layout_space.gate_boxes(stage)]
    keepouts.extend(layout_space.prop_keepouts(stage, config.NPC_RADIUS))
    return keepouts


def _strict_keepouts(stage: Stage) -> list[Keepout]:
    """가능하면 비워 둘 자리: 방해꾼과 아이템."""
    gap = config.LAYOUT_WALKER_OBSTACLE_GAP
    keepouts = [Keepout(box, gap) for box in layout_space.obstacle_boxes(stage)]
    item_gap = config.NPC_RADIUS + config.ITEM_RADIUS
    for item in stage.items:
        x, y = layout_items.item_spot(item, stage)
        keepouts.append(Keepout(layout_space.point(x, y), item_gap))
    return keepouts


# ---------------------------------------------------------------- 행인 하나
def _place_walker(
    stage: Stage,
    rng: random.Random,
    rules: _Rules,
    slot: PedestrianSpec,
    name: str,
    placed: Sequence[PedestrianSpec],
) -> PedestrianSpec:
    """행인 하나의 새 자리: 엄격하게 → 느슨하게 → 원래 자리 순으로 찾는다."""
    limits = layout_space.scatter_range(stage, slot.x, config.LAYOUT_WALKER_SCATTER)
    spacing = config.LAYOUT_WALKER_SPACING
    neighbours = [
        Keepout(layout_space.point(other.x, other.y), spacing) for other in placed
    ]
    strict = [*rules.hard, *rules.strict, *neighbours]
    for keepouts in (strict, rules.hard):
        spot = _find_spot(stage, rng, limits, keepouts)
        if spot is not None:
            return PedestrianSpec(name, *spot)
    return dataclasses.replace(slot, name=name)


def _find_spot(
    stage: Stage,
    rng: random.Random,
    limits: tuple[float, float],
    keepouts: Sequence[Keepout],
) -> Spot | None:
    """keepouts를 지키면서 줄이 열려 있는 자리를 LAYOUT_TRIES번까지 뽑아 본다."""
    for _ in range(config.LAYOUT_TRIES):
        spot = layout_space.draw_spot(stage, rng, limits, config.NPC_RADIUS)
        if spot is not None and _lane_fits(stage, spot, keepouts):
            return spot
    return None


def _lane_fits(stage: Stage, spot: Spot, keepouts: Sequence[Keepout]) -> bool:
    """spot에서 앞으로 걷는 줄이 비워 둘 자리를 지키고 내내 열린 바닥인가."""
    x, y = spot
    end = x + config.PEDESTRIAN_WALK_DISTANCE
    if not layout_space.is_clear(Box(x, end, y, y), keepouts):
        return False
    step = config.LAYOUT_LANE_STEP
    return layout_space.lane_open(stage.grid, x, end, y, config.NPC_RADIUS, step)
