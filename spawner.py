"""스테이지 데이터의 장애물·행인·승강장 기둥과 벤치·아이템·개찰구 목록을 월드에 세울 오브젝트로 만든다.

오브젝트를 월드에 넣고 충돌 쌍에 등록하는 일은 부르는 쪽(play_mode)이 한다.
"""

from collections.abc import Sequence

import bystanders
import config
import crowd
import encounters
import esc_stander
import gate
import item
import obstacle
import pedestrian
import prop
import resource
import stage_data
from game_object import GameObject
from player import Player
from resource import SpriteLookup
from stage import GateSpec, ItemSpec, ObstacleSpec, Stage

# 홀로 서는 장애물: 종류 이름 → 클래스
_SINGLES: dict[str, type[obstacle.Npc]] = {
    stage_data.TOURIST: obstacle.Tourist,
    stage_data.FLYER: obstacle.Flyer,
    stage_data.BOSS: obstacle.Boss,
    stage_data.FRIEND: encounters.Friend,
    stage_data.COWORKER: encounters.Coworker,
    stage_data.HELP_SEEKER: bystanders.HelpSeeker,
    stage_data.PHONE_WALKER: bystanders.PhoneWalker,
    stage_data.CART_GRANNY: bystanders.CartGranny,
    stage_data.ESC_STANDER: esc_stander.EscStander,
}

# 효과만 다른 아이템: 종류 이름 → 클래스 (지름길은 보낼 곳을 받아야 해서 따로 만든다)
_ITEM_CLASSES: dict[str, type[item.Item]] = {
    stage_data.BREATH: item.Breath,
    stage_data.GUM: item.Gum,
}


def spawn_obstacles(
    stage: Stage,
    player: Player,
    sprite_lookup: SpriteLookup = resource.get_sprite,
) -> list[GameObject]:
    """스테이지의 장애물 전부. 시계처럼 보이지 않는 오브젝트도 함께 들어 있다."""
    objects: list[GameObject] = []
    for spec in stage.obstacles:
        objects.extend(spawn_obstacle(spec, stage, player, sprite_lookup))
    return objects


def spawn_obstacle(
    spec: ObstacleSpec,
    stage: Stage,
    player: Player,
    sprite_lookup: SpriteLookup = resource.get_sprite,
) -> list[GameObject]:
    """장애물 한 줄(spec)을 오브젝트로 만든다. 인파는 시계와 여러 사람이라 목록으로 돌려준다."""
    if spec.kind == stage_data.CROWD:
        # 폭(y_range)을 적지 않은 인파는 그 x의 통로 폭 전체를 막는다
        segment = stage.segment_at(spec.x)
        low, high = spec.y_range or (segment.y0, segment.y1)
        return crowd.make_crowd(spec.x, low, high, spec.count, player, sprite_lookup)
    if spec.kind == stage_data.STAFF:
        return [_make_staff(spec, player, sprite_lookup)]
    npc_class = _SINGLES.get(spec.kind)
    if npc_class is None:
        raise ValueError(f"알 수 없는 장애물: {spec.kind}")
    return [npc_class(spec.x, _required_y(spec), player, sprite_lookup)]


def _required_y(spec: ObstacleSpec) -> float:
    if spec.y is None:
        raise ValueError(f"{spec.kind}에는 y 위치가 있어야 합니다: x = {spec.x}")
    return spec.y


def _make_staff(
    spec: ObstacleSpec, player: Player, sprite_lookup: SpriteLookup
) -> encounters.Staff:
    """역무원은 지켜볼 때와 딴 데 볼 때의 방향(rad)을 options로 받는다."""
    missing = {"watch_yaw", "away_yaw"} - set(spec.options)
    if missing:
        raise ValueError(
            f"{spec.kind}의 options에 {sorted(missing)}이 필요합니다: x = {spec.x}"
        )
    return encounters.Staff(
        spec.x,
        _required_y(spec),
        player,
        sprite_lookup,
        spec.options["watch_yaw"],
        spec.options["away_yaw"],
    )


def spawn_props(
    stage: Stage,
    player: Player,
    sprite_lookup: SpriteLookup = resource.get_sprite,
) -> list[prop.SolidProp]:
    """스테이지의 승강장 기둥·벤치 전부. 플레이어를 막으므로 부르는 쪽이 충돌 쌍에 넣어야 한다."""
    return [
        prop.SolidProp(spec.name, sprite_lookup(spec.name), spec.x, spec.y, player)
        for spec in stage.props
    ]


def spawn_pedestrians(
    stage: Stage, player: Player, blockers: Sequence[prop.SolidProp] = ()
) -> list[GameObject]:
    """스테이지의 행인 전부. 장애물이 아니라서 PLAYER_OBSTACLE이 아닌 자기 충돌 그룹으로 맺는다.

    blockers(기둥·벤치)는 행인도 몸으로 비껴 가므로 걷는 사람마다 알려 준다.
    """
    return [
        pedestrian.Pedestrian(spec.name, spec.x, spec.y, player, index, blockers)
        for index, spec in enumerate(stage.pedestrians)
    ]


def spawn_items(
    stage: Stage,
    player: Player,
    warp: item.Warp,
    sprite_lookup: SpriteLookup = resource.get_sprite,
) -> list[item.Item]:
    """스테이지의 아이템 전부. 지름길을 먹으면 warp(x, y)가 플레이어를 샛길 끝으로 보낸다."""
    return [
        spawn_item(spec, stage, player, warp, sprite_lookup) for spec in stage.items
    ]


def spawn_item(
    spec: ItemSpec,
    stage: Stage,
    player: Player,
    warp: item.Warp,
    sprite_lookup: SpriteLookup = resource.get_sprite,
) -> item.Item:
    """아이템 한 줄(spec)을 오브젝트로 만든다. 지름길의 자리와 보낼 곳은 shortcut_spot이 정한다."""
    is_high = spec.height == stage_data.ITEM_HIGH
    if spec.kind == stage_data.SHORTCUT:
        y, landing = shortcut_spot(spec, stage)
        return item.Shortcut(
            spec.x, y, is_high, player, landing, warp, sprite_lookup
        )
    item_class = _ITEM_CLASSES.get(spec.kind)
    if item_class is None:
        raise ValueError(f"알 수 없는 아이템: {spec.kind}")
    if spec.y is None:
        raise ValueError(f"{spec.kind}에는 y 위치가 있어야 합니다: x = {spec.x}")
    return item_class(spec.x, spec.y, is_high, player, sprite_lookup)


def shortcut_spot(spec: ItemSpec, stage: Stage) -> tuple[float, tuple[float, float]]:
    """지름길 아이템이 설 y와, 먹은 플레이어를 내려놓을 (x, y).

    옆 통로가 있으면 그 입구에 서서 통로 끝으로 보낸다. 없으면 통로 한가운데에 서서
    SHORTCUT_FORWARD_DIST만큼 앞으로 보낸다 (y를 적었으면 그 줄에 선다).
    """
    passage = stage.side_passage
    if passage is not None:
        y = passage.center_y if spec.y is None else spec.y
        return y, passage.exit_point
    y = _corridor_center(stage, spec.x) if spec.y is None else spec.y
    return y, _landing(stage, spec.x + config.SHORTCUT_FORWARD_DIST, y)


def _corridor_center(stage: Stage, x: float) -> float:
    segment = stage.segment_at(x)
    return (segment.y0 + segment.y1) / 2


def _landing(stage: Stage, x: float, y: float) -> tuple[float, float]:
    """(x, y)에 내려놓는다. 그 자리가 벽에 걸리면 그 x의 통로 한가운데로 옮긴다."""
    reach = config.PLAYER_RADIUS
    rows = range(int(y - reach), int(y + reach) + 1)
    if any(stage.grid.is_wall(int(x), row) for row in rows):
        return x, _corridor_center(stage, x)
    return x, y


def spawn_gates(
    stage: Stage,
    player: Player,
    sprite_lookup: SpriteLookup = resource.get_sprite,
) -> list[gate.GateLane]:
    """스테이지의 개찰구를 모두 칸마다 만든다 (개찰구가 없으면 빈 목록).

    닫힌 칸은 플레이어를 막으므로 부르는 쪽이 충돌 쌍에 넣어야 한다.
    """
    return [
        lane
        for spec in stage.gates
        for lane in _gate_lanes(spec, stage, player, sprite_lookup)
    ]


def _gate_lanes(
    spec: GateSpec,
    stage: Stage,
    player: Player,
    sprite_lookup: SpriteLookup,
) -> list[gate.GateLane]:
    """개찰구 하나(spec)의 칸들."""
    # 통로 폭을 칸 수로 똑같이 나눈다. 칸 번호는 y가 작은 쪽(+x를 볼 때 오른쪽)부터다
    segment = stage.segment_at(spec.x)
    lane_width = (segment.y1 - segment.y0) / spec.lanes
    sheet = gate.make_sheet(sprite_lookup)
    return [
        gate.GateLane(
            sheet,
            spec.x,
            segment.y0 + lane * lane_width,
            segment.y0 + (lane + 1) * lane_width,
            lane in spec.open_lanes,
            spec.height,
            player,
        )
        for lane in range(spec.lanes)
    ]
