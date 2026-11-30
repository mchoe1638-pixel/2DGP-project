"""플레이어 (1인칭): 가속도로 움직이는 몸, 점프·계단·넘어짐, 걸음에 맞춘 머리 흔들림, 카메라(눈) 맞추기.

이동
- W/S는 바라보는 방향으로 앞뒤, A/D는 옆걸음이다. 입력 방향은 길이 1로 맞춘다 (대각선이 더 빠르지 않게).
  한계 단계(95%~)에서는 A/D만 뒤바뀐다.
- 목표 속도 = 입력 방향 × 최고 속도. 땅에서는 ACCEL_GROUND로 목표 속도를 따라가고, 손을 떼면
  DECEL_GROUND로 멈춘다 (달리다 손을 떼면 2m 남짓 미끄러진다). 공중에서는 ACCEL_AIR로 조금만 틀 수 있고,
  손을 떼면 속도를 그대로 유지한다.
- 최고 속도: 걷기 WALK_MAX, SHIFT 달리기 RUN_MAX, 뒤로 BACK_MAX. 긴장 단계(80%~)부터는 SHIFT를 무시한다.
  땀 단계(50%~)에서는 SWEAT_SPEED_MULT, 계단을 오를 때는 STAIR_UP_SPEED, 내려갈 때는 STAIR_DOWN_SPEED,
  전단지(slow) 동안은 FLYER_SPEED_MULT를 곱한다.
- 몸은 반지름 PLAYER_RADIUS의 원이다. 벽에 막히면 x·y축을 따로 밀어 벽을 따라 미끄러지고
  (map_grid.MapGrid.move_and_slide), 막힌 축의 속도는 0이 된다. 그 축으로 WALL_BUMP_SPEED 이상이었으면 쿵 소리.
  방해물과의 충돌은 발에서 PLAYER_HEIGHT까지 선 원기둥(get_bb)으로 game_world가 검사한다.
  기둥·벤치 같은 막는 장식에 파고들면 stand_clear_of로 벽처럼 밀려 나온다 (넘어지거나 멈추지 않는다).
  밀려 나오는 속도는 PROP_SHOVE_SPEED까지라, 벤치 위로 뛰다 깊이 내려앉아도 순간이동하지 않고 몇 프레임에 걸쳐 나온다.
- SPACE: 땅에 서 있고 멈춰 있지 않을 때 JUMP_V로 뛴다. 공중에서는 GRAVITY로 떨어진다.

바닥 높이와 계단
- foot_z는 발의 높이(지도의 절대 높이, m)다. 땅에서는 바닥 높이를 EYE_FOLLOW_TIME에 걸쳐 따라가고(계단 단마다
  덜컥거리지 않게), 떠 있으면 중력으로 떨어지다 바닥에 닿으면 선다. z는 바닥에서 잰 점프 높이(땅에서는 0)다.
- 계단에서 오르막 쪽으로 움직이면 오르는 중이다: 느려지고 게이지가 STAIR_UP_GAUGE배로 오른다. 내려가는 중이면
  빨라지고, 손을 떼도 덜 줄어든다 (DECEL_GROUND × STAIR_DOWN_DECEL).
- 두 칸씩: 오르다 착지하고 STAIR_HOP_WINDOW 안에 다시 뛰면 다음 착지까지 오르막에서 느려지지 않는다.
- 오르는 중에 넘어지면 STAIR_FALL_BACK_TIME 동안 오르막 반대로 STAIR_FALL_BACK만큼 굴러떨어지고,
  화면이 흔들리며 말풍선(STAIR_FALL_TEXT)이 뜬다.

에스컬레이터·무빙워크
- 땅에 서 있으면 칸의 속도(push)만큼 실려 간다. push는 내 속도 v에 더하지 않아, 손을 떼면 v는 0이 되고
  실려 가기만 한다. 내려오는 에스컬레이터를 거슬러 오르면 실제로는 v - ESC_PUSH로 움직인다.
- 부딪히면 넘어지는지는 |v + push|로 본다: 흐름을 따라 걷기만 해도 넘어진다.
- 계단 감속·게이지 배율은 없다 (멈춘 에스컬레이터는 계단이다).
- 내 발로 ESC_ANNOUNCE_SPEED보다 빨리 새 칸에 들어서면 안내 방송이 말풍선으로 뜬다 (conveyor.Announcer).

말풍선: say()로 부탁한 글이 정한 시간 동안 뜬다 (그리는 일은 hud.py). 뒤에 한 말이 앞의 말을 덮는다.

상태: 서기(IDLE) < IDLE_SPEED_MAX ≤ 걷기(WALK) < RUN_SPEED_MIN ≤ 달리기(RUN),
그리고 공중(AIR)과 멈춤(STUNNED).
멈춤(stun) 동안은 움직이지 못한다. 넘어짐(fall)은 멈춤에 게이지·소리가 더해지고, 눈이 바닥 가까이로 내려갔다가
멈춤이 끝나면 일어서며 돌아온다.

머리 흔들림: 땅 위에서 움직인 거리만큼 걸음 위상(step_phase)이 흐른다 (한 걸음에 1).
위아래 bob_y(m)는 눈높이에 더하고, 좌우 bob_x(px)는 1인칭 팔만 민다 (벽과 빌보드는 밀지 않는다).
흔들림을 끄면(F6) 둘 다 0이지만 걸음 위상은 그대로 흘러, 팔은 계속 걸음에 맞춰 움직인다.
"""

import math
from enum import Enum, auto

from pico2d import SDLK_LSHIFT, SDLK_RSHIFT, SDLK_SPACE, SDLK_a, SDLK_d, SDLK_s, SDLK_w

import config
import game_framework
import sound
from camera import Camera
from conveyor import Announcer
from game_object import Cylinder, GameObject
from gauge import Gauge, GaugeStage
from input_state import InputState
from stage import Stage
from util import separation, unit_vector

FORWARD_KEY = SDLK_w
BACK_KEY = SDLK_s
LEFT_KEY = SDLK_a
RIGHT_KEY = SDLK_d
RUN_KEYS = (SDLK_LSHIFT, SDLK_RSHIFT)
JUMP_KEY = SDLK_SPACE

# 걸음 위상의 한 바퀴: 왼발·오른발 두 걸음. 좌우 흔들림 sin(π·위상)이 제자리로 돌아온다
STEP_CYCLE = 2.0
# 걸음걸이 이름 (config.BOB_AMP / BOB_SWAY_PX의 키)
GAIT_WALK = "walk"
GAIT_RUN = "run"
GAIT_STRAIN = "strain"  # 긴장 단계(80%~)에서 움직일 때: 배를 움켜쥐고 좌우로 크게 흔들린다


class Motion(Enum):
    """플레이어의 움직임 상태. 1인칭 팔과 머리 흔들림이 읽는다."""

    IDLE = auto()
    WALK = auto()
    RUN = auto()
    AIR = auto()
    STUNNED = auto()


def approach(
    vx: float, vy: float, target_x: float, target_y: float, max_change: float
) -> tuple[float, float]:
    """속도 (vx, vy)를 목표 (target_x, target_y) 쪽으로 최대 max_change만큼 옮긴다 (목표를 넘지 않는다)."""
    gap_x = target_x - vx
    gap_y = target_y - vy
    gap = math.hypot(gap_x, gap_y)
    if gap <= max_change:
        return target_x, target_y
    scale = max_change / gap
    return vx + gap_x * scale, vy + gap_y * scale


class Player(GameObject):
    def __init__(
        self,
        stage: Stage,
        camera: Camera,
        controls: InputState,
        gauge: Gauge,
        head_bob: bool,
    ) -> None:
        self.stage = stage
        self.camera = camera
        self.controls = controls
        self.gauge = gauge
        self.head_bob = head_bob  # 머리 흔들림을 보일지 (F6으로 바뀐다)
        self.x, self.y, _yaw = stage.player_start  # 바라보는 방향은 카메라가 갖는다
        self.foot_z = stage.grid.floor_at(self.x, self.y)  # 발 높이(m, 지도의 절대 높이)
        self.grounded = True  # 땅에 서 있는지 (아니면 떠 있다)
        self.vx = 0.0  # 수평 속도(m/s)
        self.vy = 0.0
        self.vz = 0.0  # 위로 +인 속도(m/s)
        self.state = Motion.IDLE
        self.state_time = 0.0  # 지금 상태가 이어진 시간(초)
        self.stun_remaining = 0.0  # 못 움직이는 남은 시간(초)
        self.slow_remaining = 0.0  # 전단지 때문에 느린 남은 시간(초)
        self.pace_remaining = 0.0  # 동료와 보폭을 맞춰 걷는 남은 시간(초)
        self.fallen = False  # 넘어져 있는지 (멈춤이 끝나면 일어선다)
        self.eye_base = config.EYE_HEIGHT  # 흔들림을 빼고 발에서 잰 눈높이(m)
        self.step_phase = 0.0  # 걸음 위상: 한 걸음에 1씩 오르고 STEP_CYCLE에서 0으로 돌아간다
        self._bob_amp = 0.0  # 지금 위아래 흔들림 폭(m). 걸음걸이의 목표 폭 쪽으로 서서히 옮겨 간다
        self._bob_sway = 0.0  # 지금 좌우 흔들림 폭(px)
        self.bob_y = 0.0  # 이번 프레임에 머리가 올라간 높이(m)
        self.bob_x = 0.0  # 이번 프레임에 팔이 옆으로 밀린 거리(px)
        # 계단: climbing_dir는 이번 프레임에 계단을 오르는 중일 때의 오르막 방향 (아니면 None)
        self.climbing_dir: tuple[float, float] | None = None
        self.hopping = False  # 두 칸씩 뛰는 중 (다음 착지까지 오르막에서 안 느려진다)
        self.landed_climbing = False  # 마지막 착지가 계단을 오르던 중이었는지
        self.since_landing = 0.0  # 마지막 착지부터 지난 시간(초)
        self.tumble_remaining = 0.0  # 계단에서 굴러떨어지는 남은 시간(초)
        self.tumble_dir = (0.0, 0.0)  # 굴러떨어지는 방향 (오르막의 반대)
        self.shake_remaining = 0.0  # 화면이 흔들리는 남은 시간(초)
        self.shake_duration = 0.0  # 지금 흔들림의 처음 길이(초): 남은 비율만큼 약해진다
        self.speech_text = ""  # say()로 띄운 말풍선 글
        self.speech_remaining = 0.0  # 그 말풍선이 떠 있는 남은 시간(초)
        self.announcer = Announcer()  # 에스컬레이터·무빙워크 안내 방송
        self._place_camera()

    # ------------------------------------------------------------ 상태 읽기
    @property
    def speed(self) -> float:
        """수평 속력(m/s)."""
        return math.hypot(self.vx, self.vy)

    @property
    def z(self) -> float:
        """바닥에서 잰 발 높이(m): 점프 높이. 땅에 서 있으면 0 (눈이 따라가는 지연은 치지 않는다)."""
        if self.grounded:
            return 0.0
        return self.foot_z - self.stage.grid.floor_at(self.x, self.y)

    @property
    def is_grounded(self) -> bool:
        return self.grounded

    @property
    def is_stunned(self) -> bool:
        return self.stun_remaining > 0.0

    @property
    def is_slowed(self) -> bool:
        return self.slow_remaining > 0.0

    def is_running(self) -> bool:
        """달리는 빠르기(RUN_SPEED_MIN 이상)로 움직이는 중인지 (게이지가 더 빨리 오른다)."""
        return not self.is_stunned and self.speed >= config.RUN_SPEED_MIN

    @property
    def falls_on_impact(self) -> bool:
        """지금 장애물에 부딪히면 넘어지는지: 바닥에 대한 속력 |v + push|가 FALL_SPEED 이상이면 그렇다.

        SHIFT를 누르고 있는지는 보지 않는다 (손을 뗐어도 아직 빠르면 넘어진다: 관성이 곧 위험이다).
        멈춤(stun)과 밀림(push)은 속도를 0으로 만들므로, 부딪힌 순간 효과를 걸기 전에 읽어 둬야 한다.
        """
        push_x, push_y = self.ground_push()
        return math.hypot(self.vx + push_x, self.vy + push_y) >= config.FALL_SPEED

    def ground_push(self) -> tuple[float, float]:
        """발밑의 에스컬레이터·무빙워크가 나르는 속도(m/s). 떠 있거나 보통 바닥이면 (0, 0)."""
        if not self.grounded:
            return (0.0, 0.0)
        return self.stage.grid.push_at(self.x, self.y)

    @property
    def speech_line(self) -> str | None:
        """지금 띄울 내 말풍선 글 (없으면 None)."""
        return self.speech_text if self.speech_remaining > 0.0 else None

    def gait(self) -> str | None:
        """머리 흔들림에 쓸 걸음걸이 (GAIT_*). 땅에서 걷거나 달리는 중이 아니면 None."""
        if self.state not in (Motion.WALK, Motion.RUN):
            return None
        if self.gauge.stage >= GaugeStage.STRAIN:
            return GAIT_STRAIN
        if self.state is Motion.RUN:
            return GAIT_RUN
        return GAIT_WALK

    # ------------------------------------------------------------ 입력
    def wish_input(self) -> tuple[float, float]:
        """누른 키로 정한 (앞, 오른쪽) 입력. 각각 -1, 0, 1. 한계 단계(95%~)에서는 A/D가 뒤바뀐다."""
        held = self.controls.is_held
        ahead = float(held(FORWARD_KEY)) - float(held(BACK_KEY))
        aside = float(held(RIGHT_KEY)) - float(held(LEFT_KEY))  # +가 오른쪽
        if self.gauge.stage >= GaugeStage.LIMIT:
            aside = -aside
        return ahead, aside

    def wish_direction(self, ahead: float, aside: float) -> tuple[float, float]:
        """(앞, 오른쪽) 입력을 월드 방향으로 바꾼다. 길이는 1이고, 입력이 없으면 (0, 0)."""
        length = math.hypot(ahead, aside)
        if length == 0.0:
            return 0.0, 0.0
        forward_x, forward_y = self.camera.forward
        right_x, right_y = self.camera.right
        return (
            (forward_x * ahead + right_x * aside) / length,
            (forward_y * ahead + right_y * aside) / length,
        )

    def wants_to_run(self) -> bool:
        """SHIFT를 누르고 있는지. 긴장 단계(80%~)부터는 눌러도 달리지 못한다."""
        return self.gauge.stage < GaugeStage.STRAIN and self.controls.is_held(*RUN_KEYS)

    def max_speed(self, ahead: float) -> float:
        """지금 낼 수 있는 최고 수평 속도(m/s). 뒤로 갈 때(ahead < 0)는 BACK_MAX에서 시작한다."""
        if ahead < 0.0:
            top = config.BACK_MAX
        elif self.wants_to_run():
            top = config.RUN_MAX
        else:
            top = config.WALK_MAX
        if self.gauge.stage >= GaugeStage.SWEAT:
            top *= config.SWEAT_SPEED_MULT
        top *= self._stair_speed_factor()
        if self.is_slowed:
            top *= config.FLYER_SPEED_MULT
        # 동료의 보폭은 걸을 때만 따른다. 달리면 느려지지 않아야 떨쳐 낼 수 있다
        if self.pace_remaining > 0.0 and not self.wants_to_run():
            top *= config.COWORKER_SLOW_MULT
        return top

    def gauge_multiplier(self) -> float:
        """게이지 상승에 곱할 값: 계단을 오르는 중이면 STAIR_UP_GAUGE, 아니면 1."""
        return config.STAIR_UP_GAUGE if self.climbing_dir is not None else 1.0

    def _slope(self) -> int:
        """지금 속도로 계단을 오르는 중이면 1, 내려가는 중이면 -1, 계단이 아니거나 옆걸음이면 0."""
        uphill = self.stage.grid.stair_dir_at(self.x, self.y)
        if uphill is None:
            return 0
        toward = self.vx * uphill[0] + self.vy * uphill[1]  # 오르막 쪽 속력(m/s)
        if abs(toward) < config.SLOPE_MIN_SPEED:
            return 0
        return 1 if toward > 0.0 else -1

    def _stair_speed_factor(self) -> float:
        """계단 때문에 최고 속도에 곱할 값. 두 칸씩 뛰는 중에는 오르막에서 느려지지 않는다."""
        slope = self._slope()
        if slope > 0 and not self.hopping:
            return config.STAIR_UP_SPEED
        if slope < 0:
            return config.STAIR_DOWN_SPEED
        return 1.0

    def get_bb(self) -> Cylinder | None:
        """발에서 PLAYER_HEIGHT까지 선 원기둥 (높이는 지도의 절대 높이). 점프하면 발과 함께 올라간다."""
        bottom = self.stage.grid.floor_at(self.x, self.y) + self.z
        return (
            self.x,
            self.y,
            config.PLAYER_RADIUS,
            bottom,
            bottom + config.PLAYER_HEIGHT,
        )

    # ------------------------------------------------------------ 갱신
    def update(self) -> None:
        dt = game_framework.frame_time
        self._tick_stun(dt)
        self._tick_timers(dt)
        self._steer(dt)
        self._try_jump()
        self._move(dt)
        self._ride(dt)
        self._tumble(dt)
        self._settle(dt)
        self._announce()
        climbing = self._slope() > 0
        self.climbing_dir = (
            self.stage.grid.stair_dir_at(self.x, self.y) if climbing else None
        )
        self._update_state(dt)
        self._update_eye(dt)
        self._update_bob(dt)
        self._place_camera()

    def _tick_stun(self, dt: float) -> None:
        if not self.is_stunned:
            return
        self.stun_remaining = max(0.0, self.stun_remaining - dt)
        if not self.is_stunned:
            self.fallen = False  # 멈춤이 끝나면 일어선다

    def _tick_timers(self, dt: float) -> None:
        self.slow_remaining = max(0.0, self.slow_remaining - dt)
        self.pace_remaining = max(0.0, self.pace_remaining - dt)
        self.shake_remaining = max(0.0, self.shake_remaining - dt)
        self.speech_remaining = max(0.0, self.speech_remaining - dt)

    def _steer(self, dt: float) -> None:
        """입력과 최고 속도로 정한 목표 속도 쪽으로 수평 속도를 옮긴다."""
        if self.is_stunned:
            self.vx = self.vy = 0.0
            return
        ahead, aside = self.wish_input()
        has_input = ahead != 0.0 or aside != 0.0
        if self.is_grounded and has_input:
            rate = config.ACCEL_GROUND
        elif self.is_grounded:
            rate = config.DECEL_GROUND
            if self._slope() < 0:
                rate *= config.STAIR_DOWN_DECEL  # 내려가던 계단에서는 덜 멈춘다
        elif has_input:
            rate = config.ACCEL_AIR
        else:
            return  # 공중에서 손을 떼면 속도를 그대로 둔다
        direction_x, direction_y = self.wish_direction(ahead, aside)
        top = self.max_speed(ahead)
        self.vx, self.vy = approach(
            self.vx, self.vy, direction_x * top, direction_y * top, rate * dt
        )

    def _try_jump(self) -> None:
        """SPACE로 뛴다. 계단을 오르다 착지한 지 STAIR_HOP_WINDOW 안이면 두 칸씩 뛰기가 된다."""
        if not self.is_grounded or self.is_stunned:
            return
        if not self.controls.was_pressed(JUMP_KEY):
            return
        self.hopping = (
            self.landed_climbing and self.since_landing <= config.STAIR_HOP_WINDOW
        )
        self.foot_z = max(self.foot_z, self.stage.grid.floor_at(self.x, self.y))
        self.vz = config.JUMP_V
        self.grounded = False
        sound.play_sfx(sound.JUMP)

    def _move(self, dt: float) -> None:
        """속도만큼 옮기되 벽에 막힌 축은 멈춘다. 그 축으로 빨랐으면 쿵 소리."""
        if self.vx == 0.0 and self.vy == 0.0:
            return
        moved = self.stage.grid.move_and_slide(
            self.x, self.y, self.vx * dt, self.vy * dt, config.PLAYER_RADIUS
        )
        self.x, self.y = moved.x, moved.y
        bump = config.WALL_BUMP_SPEED
        if (moved.hit_x and abs(self.vx) >= bump) or (
            moved.hit_y and abs(self.vy) >= bump
        ):
            sound.play_sfx(sound.BUMP)
        if moved.hit_x:
            self.vx = 0.0
        if moved.hit_y:
            self.vy = 0.0

    def _ride(self, dt: float) -> None:
        """에스컬레이터·무빙워크에 서 있으면 실려 간다. 벽에 막혀도 내 속도 v는 그대로다."""
        push_x, push_y = self.ground_push()
        if push_x == 0.0 and push_y == 0.0:
            return
        moved = self.stage.grid.move_and_slide(
            self.x, self.y, push_x * dt, push_y * dt, config.PLAYER_RADIUS
        )
        self.x, self.y = moved.x, moved.y

    def _announce(self) -> None:
        """에스컬레이터·무빙워크를 걷거나 뛰면 안내 방송을 띄우고 경고음을 낸다 (벌칙 없음)."""
        if not self.grounded:
            return
        line = self.announcer.check(self.stage.grid, self.x, self.y, self.speed)
        if line is not None:
            self.say(line, config.ESC_ANNOUNCE_TIME)
            sound.play_sfx(sound.WARNING)

    def _tumble(self, dt: float) -> None:
        """계단에서 굴러떨어지는 중이면 오르막 반대쪽으로 밀려 내려간다 (벽에는 막힌다)."""
        if self.tumble_remaining <= 0.0:
            return
        step = min(dt, self.tumble_remaining)
        self.tumble_remaining -= step
        distance = config.STAIR_FALL_BACK / config.STAIR_FALL_BACK_TIME * step
        moved = self.stage.grid.move_and_slide(
            self.x,
            self.y,
            self.tumble_dir[0] * distance,
            self.tumble_dir[1] * distance,
            config.PLAYER_RADIUS,
        )
        self.x, self.y = moved.x, moved.y

    def _settle(self, dt: float) -> None:
        """옮긴 자리에 발 높이를 맞춘다. 땅에서는 바닥 높이를 따라가고, 떠 있으면 중력으로 떨어진다."""
        floor = self.stage.grid.floor_at(self.x, self.y)
        if self.is_grounded:
            follow = min(1.0, dt / config.EYE_FOLLOW_TIME)
            self.foot_z += (floor - self.foot_z) * follow
            self.since_landing += dt
            return
        self.vz -= config.GRAVITY * dt
        self.foot_z += self.vz * dt
        if self.foot_z > floor:
            return
        self.foot_z = floor  # 오르막으로 뛰면 올라가는 중에도 계단에 걸린다: 바닥 아래로는 안 간다
        if self.vz <= 0.0:
            self._land()

    def _land(self) -> None:
        self.vz = 0.0
        self.grounded = True
        self.hopping = False
        self.since_landing = 0.0
        self.landed_climbing = self._slope() > 0

    def _update_state(self, dt: float) -> None:
        state = self._current_motion()
        if state is self.state:
            self.state_time += dt
        else:
            self.state = state
            self.state_time = 0.0

    def _current_motion(self) -> Motion:
        if self.is_stunned:
            return Motion.STUNNED
        if not self.is_grounded:
            return Motion.AIR
        speed = self.speed
        if speed < config.IDLE_SPEED_MAX:
            return Motion.IDLE
        if speed < config.RUN_SPEED_MIN:
            return Motion.WALK
        return Motion.RUN

    def _update_eye(self, dt: float) -> None:
        """넘어져 있으면 눈을 EYE_FALL_HEIGHT까지 내리고, 일어서면 EYE_HEIGHT로 되돌린다 (일정한 빠르기로)."""
        drop = config.EYE_HEIGHT - config.EYE_FALL_HEIGHT
        if self.fallen:
            lowered = self.eye_base - drop / config.EYE_DROP_TIME * dt
            self.eye_base = max(config.EYE_FALL_HEIGHT, lowered)
        else:
            raised = self.eye_base + drop / config.EYE_RISE_TIME * dt
            self.eye_base = min(config.EYE_HEIGHT, raised)

    def _update_bob(self, dt: float) -> None:
        """걸음 위상을 흘리고, 흔들림 폭을 걸음걸이의 목표 쪽으로 옮긴 뒤 이번 프레임의 흔들림을 정한다."""
        if self.is_grounded and not self.is_stunned:
            if self.state is Motion.RUN:
                step_length = config.STEP_LENGTH_RUN
            else:
                step_length = config.STEP_LENGTH_WALK
            self.step_phase = (
                self.step_phase + self.speed * dt / step_length
            ) % STEP_CYCLE
        gait = self.gait()
        target_amp = 0.0 if gait is None else config.BOB_AMP[gait]
        target_sway = 0.0 if gait is None else config.BOB_SWAY_PX[gait]
        blend = 1.0 - math.exp(-dt / config.BOB_BLEND_TIME)
        self._bob_amp += (target_amp - self._bob_amp) * blend
        self._bob_sway += (target_sway - self._bob_sway) * blend
        if not self.head_bob:
            self.bob_y = 0.0
            self.bob_x = 0.0
            return
        wave = math.sin(math.pi * self.step_phase)
        self.bob_y = self._bob_amp * abs(wave)
        self.bob_x = self._bob_sway * wave

    def _place_camera(self) -> None:
        eye_z = self.foot_z + self.eye_base + self.bob_y
        self.camera.place(self.x, self.y, eye_z, self._shake_offset())

    def _shake_offset(self) -> float:
        """화면을 위아래로 흔드는 크기(px). shake()로 정한 시간 동안 점점 줄어든다."""
        if self.shake_remaining <= 0.0:
            return 0.0
        fade = self.shake_remaining / self.shake_duration
        elapsed = self.shake_duration - self.shake_remaining
        wave = math.cos(2.0 * math.pi * config.SCREEN_SHAKE_HZ * elapsed)
        return config.SCREEN_SHAKE_PX * fade * wave

    # ------------------------------------------------------------ 다른 쪽에서 부르는 것
    def stun(self, duration: float) -> None:
        """duration초 동안 못 움직이게 하고 수평 속도를 0으로. 이미 멈춰 있으면 더 긴 쪽을 따른다."""
        self.stun_remaining = max(self.stun_remaining, duration)
        self.vx = 0.0
        self.vy = 0.0

    def slow(self, duration: float) -> None:
        """duration초 동안 최고 속도를 FLYER_SPEED_MULT배로 줄인다. 이미 느리면 더 긴 쪽을 따른다."""
        self.slow_remaining = max(self.slow_remaining, duration)

    def keep_pace(self, duration: float) -> None:
        """duration초 동안 옆 사람과 보폭을 맞춘다: 걸을 때만 COWORKER_SLOW_MULT배로 느려진다."""
        self.pace_remaining = duration

    def drop_pace(self) -> None:
        """맞추던 보폭을 그만둔다 (옆 사람이 떠났을 때)."""
        self.pace_remaining = 0.0

    def say(self, text: str, duration: float) -> None:
        """말풍선에 text를 duration초 동안 띄운다. 먼저 뜬 글은 덮인다."""
        self.speech_text = text
        self.speech_remaining = duration

    def shake(self, duration: float) -> None:
        """duration초 동안 화면을 흔든다. 이미 더 오래 흔들리는 중이면 그대로 둔다."""
        if duration > self.shake_remaining:
            self.shake_remaining = duration
            self.shake_duration = duration

    def push(self, direction_x: float, direction_y: float, distance: float) -> None:
        """(direction_x, direction_y) 방향으로 distance(m)만큼 떠민다.

        방향은 길이가 1이 아니어도 된다. 벽에 막히면 거기서 멈추고, 속도는 0이 된다.
        """
        length = math.hypot(direction_x, direction_y)
        self.vx = self.vy = 0.0
        if length == 0.0:
            return
        reach = distance / length
        moved = self.stage.grid.move_and_slide(
            self.x,
            self.y,
            direction_x * reach,
            direction_y * reach,
            config.PLAYER_RADIUS,
        )
        self.x, self.y = moved.x, moved.y

    def stand_clear_of(self, center_x: float, center_y: float, min_dist: float) -> None:
        """몸 중심이 (center_x, center_y)에서 min_dist 안으로 파고들었으면 바깥으로 밀려 나온다.

        벽과 같게 막는다: 가까운 벽이 있으면 거기까지만 밀리고, 파고들던 쪽의 속도는 0이 되며
        (옆으로 미끄러지는 속도는 그대로), 그 속도가 WALL_BUMP_SPEED 이상이었으면 쿵 소리가 난다.
        한 프레임에 밀리는 거리는 PROP_SHOVE_SPEED × frame_time까지다: 달려와 부딪힌 얕은 파고듦은 그 프레임에
        다 나오고, 벤치 위로 뛰다 깊이 내려앉은 것만 몇 프레임에 걸쳐 나온다 (한 번에 순간이동하지 않는다).
        눈이 한 프레임 늦지 않게 카메라도 다시 맞춘다.
        """
        away_x, away_y = separation(self.x, self.y, center_x, center_y, min_dist)
        if away_x == 0.0 and away_y == 0.0:
            return
        normal_x, normal_y = unit_vector(away_x, away_y)
        max_push = config.PROP_SHOVE_SPEED * game_framework.frame_time
        # 깊이 파고들었으면 한 프레임에 다 밀지 않고 몇 프레임에 나눠 민다 (방향은 그대로, 길이만 줄인다)
        if math.hypot(away_x, away_y) > max_push:
            away_x, away_y = normal_x * max_push, normal_y * max_push
        moved = self.stage.grid.move_and_slide(
            self.x, self.y, away_x, away_y, config.PLAYER_RADIUS
        )
        self.x, self.y = moved.x, moved.y
        into = -(self.vx * normal_x + self.vy * normal_y)  # 원 쪽으로 파고들던 속도
        if into > 0.0:
            if into >= config.WALL_BUMP_SPEED:
                sound.play_sfx(sound.BUMP)
            self.vx += normal_x * into
            self.vy += normal_y * into
        self._place_camera()

    def fall(self) -> None:
        """넘어진다: FALL_STOP_TIME 멈춤, 게이지 +FALL_GAUGE_ADD, 넘어지는 소리. 눈이 바닥 가까이로 내려간다.

        계단을 오르던 중이었으면 아래로 굴러떨어진다. 방해물이 밀거나 멈춰 속도를 0으로 만든 뒤에 불리므로,
        오르던 중인지는 이번 프레임에 움직인 기록(climbing_dir)으로 본다.
        """
        self.stun(config.FALL_STOP_TIME)
        self.fallen = True
        self.gauge.add(config.FALL_GAUGE_ADD)
        sound.play_sfx(sound.FALL)
        if self.climbing_dir is not None:
            self._start_tumble(self.climbing_dir)

    def _start_tumble(self, uphill: tuple[float, float]) -> None:
        self.tumble_dir = (-uphill[0], -uphill[1])
        self.tumble_remaining = config.STAIR_FALL_BACK_TIME
        self.shake(config.STAIR_SHAKE_TIME)
        self.say(config.STAIR_FALL_TEXT, config.STAIR_FALL_TEXT_TIME)

    def halt(self) -> None:
        """그 자리에 선다 (골인했을 때: 미끄러져 문에 부딪히지 않게). 떠 있으면 그대로 내려온다."""
        self.vx = 0.0
        self.vy = 0.0

    def teleport(self, x: float, y: float) -> None:
        """(x, y)로 옮겨 서 있는다 (지름길): 수평 속도를 0으로 하고 눈이 한 프레임 늦지 않게 카메라를 맞춘다.

        바닥에서 잰 높이는 그대로라 떠 있었다면 새 자리에서 그대로 내려온다. 벽 안인지는 보지 않는다:
        부르는 쪽이 비어 있는 자리를 골라야 한다.
        """
        lift = self.z
        self.x = float(x)
        self.y = float(y)
        self.foot_z = self.stage.grid.floor_at(self.x, self.y) + lift
        self.vx = 0.0
        self.vy = 0.0
        self.climbing_dir = None
        self.tumble_remaining = 0.0
        self._place_camera()
