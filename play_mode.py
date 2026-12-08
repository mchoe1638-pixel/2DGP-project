"""플레이 화면 (1인칭).

레이캐스터가 격자 지도의 바닥·천장·계단과 벽을 그리고, 월드에 서 있는 오브젝트(get_billboards)를
빌보드로 그린 뒤(벽과 계단에 가려지는 부분은 레이캐스터가 가린다), 그 위에 1인칭 팔과 HUD를 얹는다.
플레이어는 움직일 때마다 카메라(눈)를 자기 위치로 옮기고, 마우스는 카메라의 고개를 돌린다.
참을성 게이지는 여기서 만들고 매 프레임 흘려보낸다 (플레이어는 단계를 읽기만 한다).
장애물은 init()에서 스테이지 데이터대로 세우고, 플레이어와의 충돌은 매 프레임 움직인 뒤에 본다.
승강장의 기둥·벤치도 함께 세운다: 플레이어는 벽처럼 막혀 밀려 나올 뿐 넘어지지 않고, 낮은 벤치는 뛰어넘는다.
같은 방향으로 걸어가는 행인도 함께 세운다. 이들은 몸이 있어서 플레이어가 닿으면 몸 밖으로
밀려 나오고, 처음 닿은 순간 PEDESTRIAN_BUMP_STOP_TIME초만 멈출 뿐 넘어지지도 게이지가
오르지도 않는다 (기둥·벤치는 비껴 간다).
아이템(숨·껌·지름길)은 닿으면 먹는다. 개찰구의 닫힌 칸은 낮은 벽처럼 막지만 뛰어넘을 수 있다.
지름길을 먹으면 화면이 하얗게 번쩍이고, 가장 하얄 때 플레이어가 샛길 끝으로 옮겨진다.
가림막 같은 바닥 장식은 그림이 있을 때만 세운다. 가짜 골인이 있는 스테이지는 FakeGoal이 그 사건을
맡고, 셔터가 열리면 여기서 지도를 갈아 끼운다.

스테이지 번호는 prepare_stage로 정하고, 바꾸기 전까지는 다시 하기에도 이어진다.
행인과 아이템 자리는 init()마다 layout이 새로 뽑는다 (방해꾼·지형은 배치표 그대로, 다시 하기도 새 배치).

마우스: 화면에 들어오거나 다시 돌아오면 상대 모드로 잡아 커서를 숨기고, 나가거나 멈추면 풀어 준다.
움직인 양은 매 프레임 한 번 읽는다 (MOUSEMOTION 이벤트는 쓰지 않는다).

판이 끝나는 길은 둘이다.
- 게이지가 가득 차면 곧바로 실패 → 결과 화면.
- 골인 문 앞(goal_x)에 닿으면 문이 열리고, 시간·게이지·조작이 멈춘 채 잠깐 두었다가 성공 → 결과 화면.

ESC → 일시정지(pause_mode: ESC 계속, Q 타이틀), 창 닫기 → 종료.
디버그 키 (화면에는 켜졌다는 표시를 하지 않는다): F1~F4 게이지를 평온·땀·긴장·한계 단계 시작 값으로,
G 게이지 정지, B 충돌 원 표시(미니맵), M 미니맵, F5 광선 띠 폭 바꾸기, F6 머리 흔들림 켜기/끄기,
F7 평균 FPS를 콘솔에, F9 다음 스테이지 처음으로(마지막 다음은 첫 스테이지),
F10 높이 디버그(미니맵에 바닥 높이, 화면에 계단 가림선).
나머지 키는 InputState가 받아 두고 플레이어가 읽는다 (골인한 뒤에는 받지 않는다).

소리는 게이지 단계가 바뀔 때의 배경음 전환, 꾸르륵, 한계 단계의 심장박동, 성공·실패음을 여기서 맡는다.

인트로가 끝나고 들어올 때만 화면이 검정에서 서서히 밝아지며 시작한다 (intro_mode가 prepare_fade_in으로 예약한다).
"""

import dataclasses
import logging
import sys
from collections.abc import Sequence
from functools import partial

from pico2d import (
    SDL_KEYDOWN,
    SDL_QUIT,
    SDLK_ESCAPE,
    SDLK_F1,
    SDLK_F2,
    SDLK_F3,
    SDLK_F4,
    SDLK_F5,
    SDLK_F6,
    SDLK_F7,
    SDLK_F9,
    SDLK_F10,
    Event,
    SDLK_b,
    SDLK_g,
    SDLK_m,
    clear_canvas,
    get_events,
    update_canvas,
)

import config
import fade
import game_framework
import game_world
import gate
import input_state
import item
import layout
import pause_mode  # 순환 import지만 서로를 호출 시점에 모듈 속성으로만 쓰므로 안전하다
import pedestrian
import prop
import result_mode  # 위와 같은 이유로 안전하다
import sound
import spawner
import stage_data
from camera import Camera
from fake_goal import FakeGoal
from fps_meter import FpsMeter
from game_object import Billboard
from gauge import Gauge, GaugeStage
from hud import Hud
from input_state import InputState
from minimap import Circle, Minimap
from obstacle import PLAYER_OBSTACLE, Npc
from player import Player
from raycaster import Color, Raycaster
from stage import Stage, build_stage
from util import clamp
from viewmodel import Viewmodel

_log = logging.getLogger(__name__)

# 디버그 키: F1~F4는 게이지를 평온·땀·긴장·한계 단계의 시작 값으로 옮긴다 (값은 config의 경계값에서 따온다)
DEBUG_GAUGE_VALUES = {
    SDLK_F1: 0.0,
    SDLK_F2: float(config.STAGE_THRESHOLDS[0]),
    SDLK_F3: float(config.STAGE_THRESHOLDS[1]),
    SDLK_F4: float(config.STAGE_THRESHOLDS[2]),
}
DEBUG_FREEZE_KEY = SDLK_g  # 게이지 정지 켜기/끄기
DEBUG_BB_KEY = SDLK_b  # 충돌 원 표시 켜기/끄기
DEBUG_MINIMAP_KEY = SDLK_m  # 미니맵 켜기/끄기
DEBUG_STRIP_KEY = SDLK_F5  # 광선 띠 폭 바꾸기
DEBUG_HEAD_BOB_KEY = SDLK_F6  # 머리 흔들림 켜기/끄기
DEBUG_FPS_KEY = SDLK_F7  # 평균 FPS 기록 켜기/끄기
DEBUG_NEXT_STAGE_KEY = SDLK_F9  # 다음 스테이지 처음으로
DEBUG_HEIGHT_KEY = SDLK_F10  # 높이 디버그 켜기/끄기
DEBUG_KEYS = frozenset(
    {
        *DEBUG_GAUGE_VALUES,
        DEBUG_FREEZE_KEY,
        DEBUG_BB_KEY,
        DEBUG_MINIMAP_KEY,
        DEBUG_STRIP_KEY,
        DEBUG_HEAD_BOB_KEY,
        DEBUG_FPS_KEY,
        DEBUG_NEXT_STAGE_KEY,
        DEBUG_HEIGHT_KEY,
    }
)

stage: Stage  # init()에서 채운다
camera: Camera
gauge: Gauge
player: Player
viewmodel: Viewmodel
hud: Hud
controls: InputState
raycaster: Raycaster
minimap: Minimap
stage_number = 1  # 다음 init()에서 만들 스테이지. prepare_stage와 F9가 바꾼다
fps_meter = FpsMeter()  # 다시 하기를 눌러도 켜 둔 상태가 이어진다
head_bob_enabled = config.HEAD_BOB_ENABLED  # 머리 흔들림. F6으로 바꾼 값이 다시 하기에도 이어진다
elapsed = 0.0  # 이번 판에서 달린 시간(초). 골인한 뒤에는 흐르지 않는다
# 골인한 뒤 결과 화면까지 남은 시간(초). None이면 아직 달리는 중
goal_countdown: float | None = None
show_bb = False  # 충돌 원을 그릴지 (화면에 들어올 때마다 꺼진 채로 시작한다)
show_minimap = False  # 미니맵을 그릴지 (위와 같다)
show_heights = False  # F10 높이 디버그를 그릴지 (위와 같다)
# 검정에서 밝아지며 시작하는 연출. 인트로에서 들어올 때만 쓰고, 타이틀·결과 화면에서 들어올 때는 0이다
# 다음 init()에서 시작할 밝아짐의 길이(초). 시작하면 0으로 되돌린다
pending_fade_in = 0.0
fade_in_total = 0.0  # 이번 밝아짐의 전체 길이(초)
fade_in_left = 0.0  # 밝아짐이 끝나기까지 남은 시간(초)
# 지름길의 하얀 번쩍임: 끝나기까지 남은 시간(초)과, 가장 하얄 때 플레이어를 보낼 곳 (보낸 뒤에는 None)
warp_left = 0.0
warp_destination: tuple[float, float] | None = None


def music_for(level_of_gauge: GaugeStage) -> str:
    """게이지 단계에 맞는 배경음: 긴장 단계(80%~)부터는 긴장된 곡."""
    if level_of_gauge >= GaugeStage.STRAIN:
        return sound.BGM_TENSE
    return sound.BGM_NORMAL


def switch_music(old: GaugeStage, new: GaugeStage) -> None:
    """게이지 단계가 바뀔 때 곡을 맞춘다. 같은 곡이면 sound가 그대로 둔다."""
    sound.play_bgm(music_for(new))


def prepare_fade_in(duration: float) -> None:
    """다음 init()에서 화면이 검정에서 duration초에 걸쳐 밝아지게 예약한다 (한 번 쓰면 사라진다)."""
    global pending_fade_in
    pending_fade_in = duration


def start_fade_in() -> None:
    """예약된 밝아짐을 시작하고 예약은 지운다. 예약이 없으면 밝아짐 없이 시작한다."""
    global pending_fade_in, fade_in_total, fade_in_left
    fade_in_total = pending_fade_in
    fade_in_left = pending_fade_in
    pending_fade_in = 0.0


def prepare_stage(number: int) -> None:
    """다음 init()에서 만들 스테이지를 정한다. 다시 바꾸기 전까지는 다시 하기에도 이어진다."""
    global stage_number
    stage_number = number


# ---------------------------------------------------------------- 모드 함수
def init() -> None:
    global stage, camera, gauge, player, viewmodel, hud, controls, raycaster, minimap
    global elapsed, goal_countdown, show_bb, show_minimap, show_heights
    global warp_left, warp_destination
    game_world.clear()
    show_bb = False
    show_minimap = False
    show_heights = False
    elapsed = 0.0
    goal_countdown = None
    warp_left = 0.0
    warp_destination = None
    start_fade_in()
    stage = layout.randomize_layout(build_stage(stage_number))
    camera = Camera(*stage.player_start)
    gauge = Gauge(stage.base_rate)
    gauge.on_stage_change(switch_music)
    gauge.on_growl(partial(sound.play_sfx, sound.GROWL))
    controls = InputState()
    player = Player(stage, camera, controls, gauge, head_bob_enabled)
    viewmodel = Viewmodel(player, gauge)
    raycaster = Raycaster(stage.grid)
    minimap = Minimap(stage.grid)
    game_world.add_object(player, game_world.LAYER_PLAYER)
    for spec in stage.deco:
        game_world.add_object(prop.deco_prop(spec, stage), game_world.LAYER_PROP)
    npcs = place_obstacles()
    hud = Hud(stage, gauge, player, camera, npcs)  # 사람들이 서 있어야 경고·말풍선을 띄운다
    place_items()
    place_gates()
    place_pedestrians(place_props())
    place_standing_deco()
    place_fake_goal()
    sound.play_bgm(music_for(gauge.stage))
    input_state.set_mouse_captured(True)
    fps_meter.restart()


def place_obstacles() -> list[Npc]:
    """스테이지의 장애물을 월드에 세우고, 플레이어와 부딪히는 쌍으로 맺는다.

    플레이어는 왼쪽 목록에 한 번만 넣고, 장애물은 하나씩 오른쪽 목록에 넣는다.
    HUD가 화면 밖 경고와 말풍선을 띄울 수 있게 말을 거는 사람(Npc)들을 돌려준다.
    """
    game_world.add_collision_pair(PLAYER_OBSTACLE, player, None)
    npcs: list[Npc] = []
    for obj in spawner.spawn_obstacles(stage, player):
        game_world.add_object(obj, game_world.LAYER_OBSTACLE)
        game_world.add_collision_pair(PLAYER_OBSTACLE, None, obj)
        if isinstance(obj, Npc):
            npcs.append(obj)
    return npcs


def place_items() -> None:
    """스테이지의 아이템을 월드에 세우고, 플레이어가 닿으면 먹는 쌍으로 맺는다.

    지름길은 먹으면 start_warp를 불러 화면을 번쩍이게 한다.
    """
    game_world.add_collision_pair(item.PLAYER_ITEM, player, None)
    for pickup in spawner.spawn_items(stage, player, start_warp):
        game_world.add_object(pickup, game_world.LAYER_ITEM)
        game_world.add_collision_pair(item.PLAYER_ITEM, None, pickup)


def place_gates() -> None:
    """스테이지의 개찰구들을 칸마다 월드에 세우고, 플레이어와 부딪히는 쌍으로 맺는다.

    열린 칸은 몸이 없어서 충돌에서 빠지고 그림으로만 서 있다.
    """
    game_world.add_collision_pair(gate.PLAYER_GATE, player, None)
    for lane in spawner.spawn_gates(stage, player):
        game_world.add_object(lane, game_world.LAYER_PROP)
        game_world.add_collision_pair(gate.PLAYER_GATE, None, lane)


def place_props() -> list[prop.SolidProp]:
    """승강장의 기둥·벤치를 월드에 세우고, 플레이어와 부딪히는 쌍으로 맺는다.

    행인이 비껴 갈 수 있게 세운 것들을 돌려준다.
    """
    game_world.add_collision_pair(prop.PLAYER_PROP, player, None)
    solids = spawner.spawn_props(stage, player)
    for solid in solids:
        game_world.add_object(solid, game_world.LAYER_PROP)
        game_world.add_collision_pair(prop.PLAYER_PROP, None, solid)
    return solids


def place_pedestrians(blockers: Sequence[prop.SolidProp]) -> None:
    """스테이지의 행인을 월드에 세우고, 플레이어와 부딪히는 쌍으로 맺는다.

    장애물이 아니라서 따로 그룹을 쓴다: 부딪히면 잠깐 멈출 뿐 넘어지지도 게이지가 오르지도 않는다.
    """
    game_world.add_collision_pair(pedestrian.PLAYER_PEDESTRIAN, player, None)
    for walker in spawner.spawn_pedestrians(stage, player, blockers):
        game_world.add_object(walker, game_world.LAYER_PROP)
        game_world.add_collision_pair(pedestrian.PLAYER_PEDESTRIAN, None, walker)


def place_standing_deco() -> None:
    """바닥에 세우는 장식(멈춘 에스컬레이터의 가림막·청소 안내판)을 세운다.

    몸이 없어 충돌 쌍은 맺지 않고, 그림이 없는 장식은 생략한다.
    """
    for spec in stage.standing_deco:
        board = prop.standing_prop(spec, stage)
        if board is not None:
            game_world.add_object(board, game_world.LAYER_PROP)


def place_fake_goal() -> None:
    """가짜 골인이 있는 스테이지면 그 사건을 맡을 오브젝트를 세운다 (HUD를 만든 뒤에)."""
    if stage.fake_goal is not None:
        watcher = FakeGoal(stage, player, hud, open_shutter)
        game_world.add_object(watcher, game_world.LAYER_FX)


def open_shutter() -> None:
    """셔터가 열린 지도로 갈아 끼운다. 지도를 미리 계산해 둔 레이캐스터와 미니맵도 새로 맞춘다.

    사람과 아이템은 player.stage의 지도를 읽으므로 플레이어의 스테이지만 바꿔 주면 된다.
    """
    global stage, minimap
    if stage.shutter_open_grid is None:
        raise ValueError(f"스테이지 {stage.number}에는 셔터를 연 지도가 없습니다.")
    stage = dataclasses.replace(stage, grid=stage.shutter_open_grid)
    player.stage = stage
    raycaster.set_grid(stage.grid)
    minimap = Minimap(stage.grid)


def silence_music() -> None:
    """배경음과 심장박동을 멈춘다. 이미 울리기 시작한 효과음(성공·실패음 포함)은 끝까지 울린다."""
    sound.stop_bgm()
    sound.stop_heartbeat()


def finish() -> None:
    silence_music()
    game_world.clear()
    input_state.set_mouse_captured(False)


def pause() -> None:
    input_state.set_mouse_captured(False)


def resume() -> None:
    # 멈춘 동안 뗀 키는 KEYUP을 받지 못했으니, 모두 뗀 것으로 치고 다시 시작한다
    controls.release_all()
    input_state.set_mouse_captured(True)
    fps_meter.restart()  # 멈춰 있던 시간이 평균 FPS에 섞이지 않게


# ---------------------------------------------------------------- 입력
def toggle_head_bob() -> None:
    """머리 흔들림을 켜고 끈다 (꺼도 1인칭 팔은 걸음에 맞춰 움직인다)."""
    global head_bob_enabled
    head_bob_enabled = not head_bob_enabled
    player.head_bob = head_bob_enabled


def skip_to_next_stage() -> None:
    """F9: 다음 스테이지를 처음부터 연다 (마지막 스테이지 다음은 첫 스테이지)."""
    prepare_stage(stage_data.next_stage_number(stage_number))
    _log.info("F9: 스테이지 %d로 건너뜁니다.", stage_number)
    game_framework.change_mode(sys.modules[__name__])


def handle_debug_key(key: int) -> None:
    """디버그 키 하나를 처리한다 (어떤 키가 무엇인지는 모듈 설명 참고)."""
    global show_bb, show_minimap, show_heights
    if key == DEBUG_BB_KEY:
        show_bb = not show_bb
    elif key == DEBUG_MINIMAP_KEY:
        show_minimap = not show_minimap
    elif key == DEBUG_HEIGHT_KEY:
        show_heights = not show_heights
    elif key == DEBUG_STRIP_KEY:
        raycaster.cycle_strip_width()
    elif key == DEBUG_HEAD_BOB_KEY:
        toggle_head_bob()
    elif key == DEBUG_FPS_KEY:
        fps_meter.toggle()
    elif key == DEBUG_NEXT_STAGE_KEY:
        skip_to_next_stage()
    elif key == DEBUG_FREEZE_KEY:
        gauge.toggle_debug_freeze()
    else:
        gauge.set_value(DEBUG_GAUGE_VALUES[key])


def handle_event(event: Event) -> None:
    if event.type == SDL_QUIT:
        game_framework.quit()
    elif event.type == SDL_KEYDOWN and event.key == SDLK_ESCAPE:
        game_framework.push_mode(pause_mode)
    elif event.type == SDL_KEYDOWN and event.key in DEBUG_KEYS:
        handle_debug_key(event.key)
    elif goal_countdown is None:  # 골인한 뒤에는 조작을 받지 않는다
        controls.handle_event(event)


def handle_events() -> None:
    depth = len(game_framework.stack)
    for event in get_events():
        handle_event(event)
        restarted = event.type == SDL_KEYDOWN and event.key == DEBUG_NEXT_STAGE_KEY
        if restarted or len(game_framework.stack) != depth:
            # 일시정지가 쌓였거나 새 판이 열렸다: ESC를 연달아 받아도 한 번만 쌓이고,
            # 새 판이 앞 판의 입력을 받지 않도록 남은 입력은 버린다
            return


# ---------------------------------------------------------------- 판 진행
def finish_run(cleared: bool) -> None:
    """이번 판의 결과를 정해 결과 화면으로 넘어간다."""
    result = result_mode.RunResult(cleared, elapsed, gauge.value, stage.number)
    result_mode.prepare(result)
    game_framework.change_mode(result_mode)


def start_goal_sequence() -> None:
    """문을 열고 플레이어를 세운다. 잠깐 뒤 결과 화면으로 넘어간다."""
    global goal_countdown
    raycaster.set_door_open(True)
    controls.release_all()
    player.halt()  # 미끄러지다 닫힌 문 칸에 부딪혀 쿵 소리가 나지 않게
    goal_countdown = config.GOAL_RESULT_DELAY
    silence_music()
    sound.play_sfx(sound.CLEAR)


def fail_run() -> None:
    """실패음을 울리고 곧바로 결과 화면으로 넘어간다 (그 뒤는 정적)."""
    silence_music()
    sound.play_sfx(sound.FAIL)
    finish_run(cleared=False)


def check_run_end() -> None:
    """게이지가 가득 찼으면 실패, 골인 문 앞에 닿았으면 골인 연출을 시작한다.

    같은 프레임에 둘이 겹치면 실패가 먼저다 (게이지는 플레이어가 움직이기 전에 오른다).
    """
    if gauge.is_full:
        fail_run()
    elif player.x >= stage.goal_x:
        start_goal_sequence()


def start_warp(x: float, y: float) -> None:
    """지름길을 먹었을 때: 화면이 하얗게 번쩍이고, 가장 하얄 때 플레이어를 (x, y)로 옮긴다."""
    global warp_left, warp_destination
    warp_left = config.SHORTCUT_FLASH_TIME
    warp_destination = (x, y)


def update_warp(dt: float) -> None:
    """번쩍임을 흘린다. 덮이는 시간이 다 지나 가장 하얘진 순간에 플레이어를 옮긴다."""
    global warp_left, warp_destination
    if warp_left <= 0.0:
        return
    warp_left = max(0.0, warp_left - dt)
    if warp_destination is not None and warp_left <= config.SHORTCUT_FADE:
        player.teleport(*warp_destination)
        warp_destination = None


def warp_alpha() -> float:
    """하얀 번쩍임의 짙기(0~1): SHORTCUT_FADE초 동안 하얘졌다가 같은 시간 동안 걷힌다."""
    from_peak = abs(warp_left - config.SHORTCUT_FADE) / config.SHORTCUT_FADE
    return clamp(0.0, 1.0 - from_peak, 1.0)


def update_run(dt: float) -> None:
    """달리는 중의 한 프레임: 시간과 게이지를 흘리고, 움직이고, 부딪히고, 끝났는지 본다."""
    global elapsed
    elapsed += dt
    update_warp(dt)  # 옮겨졌다면 이번 프레임의 움직임은 옮겨진 곳에서 시작한다
    gauge.step(dt, player.is_running(), player.gauge_multiplier())
    # 심장박동은 한계 단계(95%~)에서만: 가득 찬(실패) 프레임에는 새로 울리지 않는다
    sound.update_heartbeat(dt, gauge.stage is GaugeStage.LIMIT)
    game_world.update()
    game_world.handle_collisions()  # 모두 움직인 뒤의 위치로 겹침을 본다
    check_run_end()


def update_goal_sequence(dt: float, remaining: float) -> None:
    """골인한 뒤의 한 프레임: 시간·게이지·충돌은 멈추고 월드만 흐른다. 다 되면 결과 화면으로."""
    global goal_countdown
    game_world.update()
    goal_countdown = remaining - dt
    if goal_countdown <= 0.0:
        finish_run(cleared=True)


def update() -> None:
    global fade_in_left
    dt = game_framework.frame_time
    fade_in_left = max(0.0, fade_in_left - dt)
    # 마우스 움직임은 매 프레임 읽어 비운다 (골인한 뒤에 쌓인 양이 나중에 한꺼번에 튀지 않게)
    mouse_dx, mouse_dy = input_state.poll_mouse()
    if goal_countdown is None:
        camera.look(mouse_dx, mouse_dy)
        update_run(dt)
    else:
        update_goal_sequence(dt, goal_countdown)
    viewmodel.update()
    hud.update()
    controls.end_frame()
    fps_meter.tick(raycaster.strip_w)


# ---------------------------------------------------------------- 그리기
def floor_color() -> Color:
    """지금 밟고 있는 바닥의 색: 계단 위면 계단 색."""
    if stage.grid.is_stairs(player.x, player.y):
        return config.FLOOR_COLOR_STAIRS
    return config.FLOOR_COLOR


def billboards() -> list[Billboard]:
    """이번 프레임에 월드에 세울 그림들 (그리지 않는 오브젝트는 건너뛴다)."""
    return [
        board for obj in game_world.all_objects() for board in obj.get_billboards()
    ]


def collision_circles() -> list[Circle]:
    """미니맵에 찍을 충돌 원 (x, y, 반지름): 지금 몸이 있는 오브젝트만, 플레이어는 빼고."""
    circles: list[Circle] = []
    for obj in game_world.all_objects():
        cylinder = obj.get_bb()
        if cylinder is not None and obj is not player:
            circles.append((cylinder[0], cylinder[1], cylinder[2]))
    return circles


def draw_scene() -> None:
    """화면 한 장 전체: 월드·1인칭 팔·HUD·미니맵을 그리고, 그 위에 화면 효과(검정 밝아짐·하얀 번쩍임)를 덮는다.

    일시정지 화면도 이 장면을 깔고 그 위에 어둠을 얹는다 (캔버스 비우기와 내보내기는 부르는 쪽이 한다).
    """
    raycaster.render(camera, floor_color(), elapsed)
    raycaster.draw_billboards(camera, billboards())
    if show_heights:
        raycaster.draw_occlusion_marks()
    viewmodel.draw()
    hud.draw()
    if show_minimap or show_heights:  # 높이 디버그는 미니맵을 끈 채 켜도 보인다
        minimap.draw(
            camera, collision_circles(), show_bb=show_bb, show_heights=show_heights
        )
    if fade_in_left > 0.0:
        fade.to_black(fade_in_left / fade_in_total)
    fade.to_white(warp_alpha())  # 번쩍이지 않을 때는 0이라 아무것도 그리지 않는다


def draw() -> None:
    clear_canvas()
    draw_scene()
    update_canvas()
