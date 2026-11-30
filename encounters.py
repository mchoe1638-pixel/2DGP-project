"""플레이어를 보고 끼어드는 사람: 아는 친구·역무원·아는 동료.

셋 다 벽(가림벽·기둥 포함)에 가리면 알아보지 못한다. 바닥 높이 차이는 시선에 치지 않는다.
"""

import math
from enum import Enum

import config
import resource
import sound
from game_object import GameObject
from map_grid import MapGrid
from obstacle import NO_MARKER, PLAYER_OBSTACLE, Npc, StandingNpc
from player import Player
from resource import Sprite, SpriteLookup
from stage import GateSpec, Stage
from util import clamp, unit_vector


def has_line_of_sight(
    grid: MapGrid, x0: float, y0: float, x1: float, y1: float
) -> bool:
    """(x0, y0)에서 (x1, y1)까지 사이에 벽 칸이 없는지."""
    dx, dy = x1 - x0, y1 - y0
    count = max(1, math.ceil(math.hypot(dx, dy) / config.SIGHT_SAMPLE_STEP))
    points = ((x0 + dx * i / count, y0 + dy * i / count) for i in range(1, count))
    return not any(grid.is_wall(math.floor(x), math.floor(y)) for x, y in points)


def _closed_at(stage: Stage, spec: GateSpec, y: float) -> bool:
    """개찰구 spec에서 y 위치가 닫힌 칸인지."""
    segment = stage.segment_at(spec.x)
    lane = int((y - segment.y0) * spec.lanes // (segment.y1 - segment.y0))
    return lane not in spec.open_lanes


class FriendPhase(Enum):
    WAIT = "wait"  # 알아보기 전
    CHASE = "chase"  # 알아보고 달려오는 중
    DONE = "done"  # 붙잡았거나 놓쳐서 떠나는 중


class Friend(Npc):
    """아는 친구: 알아보면 달려와 붙잡고 수다를 떤다.

    달리는 방향을 천천히 틀기 때문에 마지막 순간에 옆으로 비키면 지나쳐 가고, 벽이나 기둥 뒤에
    숨으면 놓친다. 지나쳤거나 놓치면 포기하고 사라진다.
    """

    sheet = "npc_friend_front"

    def __init__(
        self,
        x: float,
        y: float,
        player: Player,
        sprite_lookup: SpriteLookup = resource.get_sprite,
    ) -> None:
        super().__init__(x, y, player, sprite_lookup)
        self.phase = FriendPhase.WAIT
        self._heading = 0.0  # 달리는 방향(rad)
        self._unseen = 0.0  # 플레이어가 벽에 가린 채 흐른 시간(초)

    def affect(self, player: Player) -> None:
        self.phase = FriendPhase.DONE
        player.stun(config.FRIEND_CHAT_TIME)
        player.gauge.add(config.FRIEND_GAUGE_ADD)
        self.say(config.FRIEND_SPEECH_TEXT, config.FRIEND_CHAT_TIME)
        self.leave(config.FRIEND_CHAT_TIME)

    def behave(self, dt: float) -> None:
        if self.phase is FriendPhase.WAIT:
            self._look_for_player()
        elif self.phase is FriendPhase.CHASE:
            self._chase(dt)

    def _sees_player(self) -> bool:
        return has_line_of_sight(
            self.grid, self.x, self.y, self.player.x, self.player.y
        )

    def _angle_to_player(self) -> float:
        return math.atan2(self.player.y - self.y, self.player.x - self.x)

    def _look_for_player(self) -> None:
        if self.distance_to_player() > config.FRIEND_NOTICE_DIST:
            return
        if not self._sees_player():
            return
        self.phase = FriendPhase.CHASE
        self._heading = self._angle_to_player()
        sound.play_sfx(sound.WARNING)
        self.say(config.FRIEND_SPEECH_TEXT, config.NPC_SPEECH_TIME)

    def _chase(self, dt: float) -> None:
        self._unseen = 0.0 if self._sees_player() else self._unseen + dt
        turn = math.remainder(self._angle_to_player() - self._heading, math.tau)
        # 플레이어가 옆보다 뒤에 있으면 지나친 것이다
        if self._unseen >= config.FRIEND_LOST_TIME or abs(turn) > math.pi / 2.0:
            self._give_up()
            return
        limit = config.FRIEND_TURN_RATE * dt
        self._heading += clamp(-limit, turn, limit)
        step = config.FRIEND_SPEED * dt
        self._move(math.cos(self._heading) * step, math.sin(self._heading) * step)

    def _give_up(self) -> None:
        self.phase = FriendPhase.DONE
        self.active = False
        self.leave()

    def frame_index(self) -> int:
        reacting = self.phase is FriendPhase.CHASE or self.speech_line is not None
        return 1 if reacting else 0

    @property
    def is_alerting(self) -> bool:
        return self.phase is FriendPhase.CHASE


class Staff(StandingNpc):
    """역무원: 개찰구 곁에 서서 고개를 돌려 가며 지켜본다.

    보고 있는 부채꼴 안에서 닫힌 칸을 점프로 넘는 것을 보면 호루라기를 불고, 플레이어가 땅에
    내려서면 붙잡는다. 열린 칸으로 지나가면 붙잡지 않는다. 그림은 늘 플레이어 쪽을 보므로,
    지켜보는 동안에는 머리 위에 "!"를 띄워 알린다.
    """

    sheet = "npc_staff_front"

    def __init__(
        self,
        x: float,
        y: float,
        player: Player,
        sprite_lookup: SpriteLookup = resource.get_sprite,
        watch_yaw: float = math.pi,
        away_yaw: float = 0.0,
    ) -> None:
        super().__init__(x, y, player, sprite_lookup)
        self.watch_yaw = watch_yaw  # 지켜볼 때 보는 방향(rad)
        self.away_yaw = away_yaw  # 딴 데를 볼 때 보는 방향(rad)
        self._cycle = 0.0
        self._last_x = player.x  # 바로 앞에 본 플레이어의 x
        self._was_airborne = False
        self._saw_jump = False  # 이번 점프를 보았다
        self._jumped_gate = False  # 이번 점프로 닫힌 칸을 넘었다
        self._pending = False  # 호루라기를 불었고 내려서면 붙잡는다
        self._exclaim = resource.find_sprite("fx_exclaim", NO_MARKER)

    @property
    def is_watching(self) -> bool:
        period = config.STAFF_WATCH_TIME + config.STAFF_AWAY_TIME
        return self._cycle % period < config.STAFF_WATCH_TIME

    def sees(self, x: float, y: float) -> bool:
        """(x, y)가 지금 보고 있는 부채꼴 안에 있고 벽에 가리지 않았는지."""
        if math.hypot(x - self.x, y - self.y) > config.STAFF_SIGHT_DIST:
            return False
        gaze = self.watch_yaw if self.is_watching else self.away_yaw
        angle = math.atan2(y - self.y, x - self.x)
        off = abs(math.remainder(angle - gaze, math.tau))
        if off > math.radians(config.STAFF_SIGHT_ANGLE_DEG) / 2.0:
            return False
        return has_line_of_sight(self.grid, self.x, self.y, x, y)

    def behave(self, dt: float) -> None:
        self._cycle += dt
        airborne = not self.player.grounded
        if (airborne or self._was_airborne) and not self._pending:
            self._observe_jump()
        if not airborne:
            if self._pending:
                self._grab()
            self._saw_jump = self._jumped_gate = False
        self._was_airborne = airborne
        self._last_x = self.player.x

    def _observe_jump(self) -> None:
        x, y = self.player.x, self.player.y
        self._saw_jump = self._saw_jump or self.sees(x, y)
        low, high = sorted((self._last_x, x))
        stage = self.player.stage
        self._jumped_gate = self._jumped_gate or any(
            low < spec.x <= high and _closed_at(stage, spec, y) for spec in stage.gates
        )
        if self._saw_jump and self._jumped_gate:
            self._pending = True
            sound.play_sfx(sound.WARNING)
            self.say(config.STAFF_SPEECH_TEXT, config.STAFF_GRAB_TIME)

    def _grab(self) -> None:
        self._pending = False
        self.player.stun(config.STAFF_GRAB_TIME)
        self.say(config.STAFF_SPEECH_TEXT, config.STAFF_GRAB_TIME)

    def frame_index(self) -> int:
        return 1 if self._pending or self.speech_line is not None else 0

    def head_marker(self) -> tuple[Sprite, int] | None:
        if self._exclaim is None or not (self.is_watching or self._pending):
            return None
        return self._exclaim, 0

    @property
    def is_alerting(self) -> bool:
        return self._pending


class CoworkerPhase(Enum):
    WAIT = "wait"  # 알아보기 전
    FOLLOW = "follow"  # 옆에 붙어 같이 걷는 중
    DONE = "done"  # 떨어져 나가는 중


class Coworker(Npc):
    """아는 동료: 가까이 오면 옆에 붙어 같이 걷는다.

    같이 걷는 동안 걷는 플레이어는 느려진다. COWORKER_SHAKE_SPEED 이상으로 한동안 달리면 떨쳐
    내고, 시간이 다 되어도 떠난다. 정면으로 부딪히면 커피를 받아 게이지가 오른다.
    """

    sheet = "npc_coworker_front"

    def __init__(
        self,
        x: float,
        y: float,
        player: Player,
        sprite_lookup: SpriteLookup = resource.get_sprite,
    ) -> None:
        super().__init__(x, y, player, sprite_lookup)
        self.phase = CoworkerPhase.WAIT
        self._side = 1.0  # 붙는 쪽: +1은 플레이어의 왼쪽, -1은 오른쪽
        self._follow_time = 0.0
        self._shake_time = 0.0  # 떨쳐 낼 만큼 빠르게 달린 시간(초)

    def handle_collision(self, group: str, other: GameObject) -> None:
        if group != PLAYER_OBSTACLE or other is not self.player or not self.active:
            return
        if self._is_head_on():
            super().handle_collision(group, other)
            return
        self.player.stand_clear_of(self.x, self.y, self.radius + config.PLAYER_RADIUS)

    def _is_head_on(self) -> bool:
        speed = self.player.speed
        if speed < config.COWORKER_HEAD_ON_SPEED:
            return False
        toward_x, toward_y = unit_vector(
            self.x - self.player.x, self.y - self.player.y
        )
        aim = (self.player.vx * toward_x + self.player.vy * toward_y) / speed
        return aim >= config.COWORKER_HEAD_ON_COS

    def affect(self, player: Player) -> None:
        self.phase = CoworkerPhase.DONE
        player.drop_pace()
        player.gauge.add(config.COWORKER_GAUGE_ADD)
        self.leave()

    def behave(self, dt: float) -> None:
        if self.phase is CoworkerPhase.WAIT:
            self._look_for_player()
        elif self.phase is CoworkerPhase.FOLLOW:
            self._follow(dt)

    def _look_for_player(self) -> None:
        if self.distance_to_player() > config.COWORKER_NOTICE_DIST:
            return
        px, py = self.player.x, self.player.y
        if not has_line_of_sight(self.grid, self.x, self.y, px, py):
            return
        forward_x, forward_y = self.player.camera.forward
        cross = forward_x * (self.y - py) - forward_y * (self.x - px)
        self._side = 1.0 if cross >= 0.0 else -1.0
        self.phase = CoworkerPhase.FOLLOW
        self.player.keep_pace(config.COWORKER_FOLLOW_TIME)
        self.say(config.COWORKER_SPEECH_TEXT, config.NPC_SPEECH_TIME)

    def _follow(self, dt: float) -> None:
        self._follow_time += dt
        running = self.player.speed >= config.COWORKER_SHAKE_SPEED
        self._shake_time = self._shake_time + dt if running else 0.0
        shaken = self._shake_time >= config.COWORKER_SHAKE_TIME
        if shaken or self._follow_time >= config.COWORKER_FOLLOW_TIME:
            self._part()
            return
        forward_x, forward_y = self.player.camera.forward
        gap = self._side * config.COWORKER_SIDE_GAP
        dx = self.player.x - forward_y * gap - self.x
        dy = self.player.y + forward_x * gap - self.y
        distance = math.hypot(dx, dy)
        reach = config.COWORKER_SPEED * dt
        if distance > reach:
            dx, dy = dx * reach / distance, dy * reach / distance
        self._move(dx, dy)

    def _part(self) -> None:
        self.phase = CoworkerPhase.DONE
        self.active = False
        self.player.drop_pace()
        self.leave()

    def frame_index(self) -> int:
        reacting = self.phase is CoworkerPhase.FOLLOW or self.speech_line is not None
        return 1 if reacting else 0
