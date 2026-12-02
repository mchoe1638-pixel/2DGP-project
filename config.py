"""BLADDER RUN 설정값.

게임 규칙·밸런스에 쓰이는 숫자는 모두 이 파일에서만 정의한다.
다른 모듈은 값을 읽기만 하고, 같은 숫자를 다시 적지 않는다.

단위: 월드는 m·s·rad (1칸 = 1m, 예전 60px = 1m). 화면에 그리는 값만 px이다.
"""

import os

# ---------------------------------------------------------------- 경로
MANIFEST_RELATIVE_PATH = os.path.join("resource", "image", "manifest.json")
ASSET_FOLDER_FALLBACK = "bladder_run_resource"


def find_asset_root(base_dir: str) -> str:
    """`resource/` 폴더를 품고 있는 폴더(= manifest의 file 경로 기준)를 찾는다.

    코드와 같은 폴더에 resource/ 가 있으면 그곳을, 없으면 bladder_run_resource/ 를 쓴다.
    """
    candidates = (base_dir, os.path.join(base_dir, ASSET_FOLDER_FALLBACK))
    for candidate in candidates:
        if os.path.isfile(os.path.join(candidate, MANIFEST_RELATIVE_PATH)):
            return candidate
    raise FileNotFoundError(
        "resource 폴더를 찾을 수 없습니다. "
        f"다음 위치 중 한 곳에 resource/image/manifest.json 이 있어야 합니다: {', '.join(candidates)}"
    )


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ASSET_ROOT = find_asset_root(BASE_DIR)
MANIFEST_PATH = os.path.join(ASSET_ROOT, MANIFEST_RELATIVE_PATH)
SOUND_DIR = os.path.join(ASSET_ROOT, "resource", "sound")
FONT_DIR = os.path.join(ASSET_ROOT, "resource", "font")
FONT_REGULAR = os.path.join(FONT_DIR, "Galmuri11.ttf")
FONT_BOLD = os.path.join(FONT_DIR, "Galmuri11-Bold.ttf")

# ---------------------------------------------------------------- 화면 / 루프
SCREEN_W = 1280
SCREEN_H = 720
MAX_FRAME_TIME = (
    0.05  # 창을 끌거나 로딩이 길어도 한 프레임이 이 시간 이상 흐르지 않게 한다
)

# ---------------------------------------------------------------- 스프라이트
FOOT_OFFSET = 3  # 캐릭터 발이 바닥 윗면보다 이만큼 파묻혀 보이게 그린다
DEFAULT_ANIM_FPS = 2  # manifest에 fps가 없는 시트(NPC 등)의 기본 애니메이션 속도

# ---------------------------------------------------------------- 렌더링 (레이캐스팅)
FOV_DEG = 75  # 가로 시야각(도)
RAY_STRIP_W = 4  # 광선 하나가 맡는 화면 세로 띠의 폭(px). 시작 값
RAY_STRIP_CHOICES = (2, 4, 8)  # F5로 돌아가며 고르는 띠 폭(px)
RAY_MIN_DIST = 0.05  # 벽에 바짝 붙어도 벽까지 거리를 이보다 짧게 치지 않는다(m)
WALL_HEIGHT = 3.0  # 벽 높이(m)
PITCH_MAX_PX = 220  # 위아래로 볼 때 지평선이 화면 가운데에서 움직이는 최대 거리(px)
FOG_K = 0.035  # 거리 어둡게: 밝기 = 1 / (1 + 거리 × FOG_K)
SIDE_SHADE = 0.86  # y축에 수직인 벽면(side 1)은 이만큼 더 어둡게
GRADIENT_BANDS = 8  # 그림이 없을 때 바닥·천장을 이 개수의 단색 띠로 나눠 칠한다 (바닥 캐스팅 없음)
CEIL_COLOR = (150, 144, 156)  # 천장 그림이 없을 때의 띠 색
FLOOR_COLOR = (206, 202, 192)  # 바닥 그림이 없을 때의 띠 색
FLOOR_COLOR_STAIRS = (196, 176, 148)  # 계단 구역의 바닥 색 (그림이 없을 때, 먼 계단 덩어리)
# 천장·바닥 그림: 새 그림 폴더 안의 BG_IMAGE_DIR에서 읽는다. 걷기 시트는 이름 뒤에 _anim을 붙인 파일이다
BG_IMAGE_DIR = "image"
BG_CEIL_IMAGE = "bg_ceiling"
BG_FLOOR_IMAGE = "bg_floor"
BG_STAIRS_IMAGE = "bg_floor_stairs"  # 계단 위에 서 있을 때의 바닥
BG_ANIM_SUFFIX = "_anim"
BG_ANIM_FRAMES = 12  # 걷기 시트에 세로로 쌓인 프레임 수
# 걷기 시트가 한 바퀴 도는 데 걸어야 하는 거리(m) = 그림의 무늬가 되풀이되는 간격
BG_CEIL_PERIOD = 1.5  # 형광등 간격
BG_FLOOR_PERIOD = 1.5  # 0.75m 타일 두 장
BG_STAIRS_PERIOD = 1.0  # 계단 한 칸
# 몸을 돌릴 때 그림을 가로로 미는 속도: 한 바퀴(360°) 돌면 그림이 이만큼의 화면 폭을 지나간다.
# 4면 90° 돌 때마다 정확히 한 장이 지나가 (네모난 타일 바닥은 90°마다 같은 모습이다) 한 바퀴를
# 돌면 제자리로 돌아오고, 벽이 화면 가운데에서 쓸려 가는 속도와도 2% 남짓밖에 차이 나지 않는다
BG_PAN_WIDTHS_PER_TURN = 4
SPRITE_M_PER_PX = 0.014  # 스프라이트 그림 1px이 월드에서 차지하는 높이(m)
BILLBOARD_MIN_DIST = 0.2  # 눈앞(카메라 앞으로)이 이보다 가까운 빌보드는 그리지 않는다(m)
DECO_WALL_INSET = 0.6  # 벽에 건 장식이 벽면에서 이만큼 앞에 선다(m)
DECO_SIGN_Z = 2.0  # 벽에 건 표지판 그림 아래끝의 높이(m)
# 벽 텍스처가 manifest에 없을 때 대신 칠하는 단색
WALL_FALLBACK_COLORS = {
    "tex_wall_tile": (150, 160, 170),
    "tex_wall_ad": (170, 140, 120),
    "tex_wall_stairs": (130, 120, 110),
    "tex_wall_sign_wc": (230, 200, 60),
    "tex_door_wc": (60, 110, 210),  # 닫힌 문: 파랑
    "tex_wall_escalator": (124, 196, 218),  # 에스컬레이터 칸막이
    "tex_wall_construction": (255, 210, 63),  # 공사 가림막
    "tex_shutter": (154, 163, 173),  # 내려진 셔터
    "tex_door_wc_cleaning": (255, 138, 61),  # 청소 중인 문
}
DOOR_OPEN_FALLBACK_COLOR = (70, 180, 90)  # 열린 문: 초록

# ---------------------------------------------------------------- 마우스
MOUSE_SENS_YAW = 0.0025  # rad / px
MOUSE_SENS_PITCH = 0.9  # px / px
MOUSE_INVERT_Y = False  # True면 마우스를 내릴 때 위를 본다

# ---------------------------------------------------------------- 이동 / 점프 (m, s)
WALK_MAX = 3.3  # 걷기 최고 속도(m/s)
RUN_MAX = 6.7  # SHIFT 달리기 최고 속도(m/s)
BACK_MAX = 2.0  # 뒤로 걸을 때 최고 속도(m/s)
ACCEL_GROUND = 9.0  # 땅에서 입력이 있을 때 가속(m/s²)
DECEL_GROUND = 10.0  # 땅에서 입력이 없을 때 감속(m/s²)
ACCEL_AIR = 2.5  # 공중에서 방향을 바꾸는 가속(m/s²)
JUMP_V = 4.7  # 점프 첫 속도(m/s). 정점 약 0.79m, 체공 약 0.67초
GRAVITY = 14.0  # m/s²
PLAYER_RADIUS = 0.3  # 플레이어 충돌 원 반지름(m)
EYE_HEIGHT = 1.6  # 서 있을 때 눈높이(m)
EYE_FALL_HEIGHT = 0.5  # 넘어졌을 때 눈높이(m)
FALL_SPEED = 4.5  # 이 수평 속도(m/s) 이상으로 장애물에 부딪히면 넘어진다
WALL_BUMP_SPEED = 5.0  # 이 속도(m/s) 이상으로 벽에 부딪히면 쿵 소리
CROWD_PUSH = 2.0  # 인파에 닿으면 뒤로 밀려나는 거리(m)
HIGH_ITEM_Z = 2.1  # 'high' 아이템이 떠 있는 높이(m)
HIGH_ITEM_NEED_Z = 0.3  # 'high' 아이템을 먹으려면 발이 이만큼 떠 있어야 한다(m)
COLLISION_SUBSTEP = 0.25  # 한 번에 이보다 길게 움직이면 나눠서 벽을 검사한다(m)
IDLE_SPEED_MAX = 0.3  # 수평 속도(m/s)가 이보다 느리면 서 있는 것(Idle)으로 친다
RUN_SPEED_MIN = 4.0  # 수평 속도(m/s)가 이 이상이면 달리는 것(Run)으로 친다. 게이지가 더 빨리 오른다
EYE_DROP_TIME = 0.2  # 넘어질 때 눈이 EYE_FALL_HEIGHT까지 내려가는 시간(초)
EYE_RISE_TIME = 0.3  # 다시 일어설 때 눈이 EYE_HEIGHT로 돌아오는 시간(초)

# ---------------------------------------------------------------- 바닥 높이 / 계단 (m, s)
STEP_MAX = 0.45  # 옆 칸과 바닥 높이 차가 이 값 이하면 넘어간다. 더 크면 벽처럼 막힌다
EYE_FOLLOW_TIME = 0.15  # 땅에서 발 높이가 바닥 높이를 따라가는 시간(초). 단마다 안 덜컥거리게
STAIR_UP_SPEED = 0.7  # 계단을 오를 때 최고 속도에 곱한다
STAIR_UP_GAUGE = 1.3  # 계단을 오를 때 게이지 상승에 곱한다 (껌 효과 중에는 오르지 않음)
STAIR_DOWN_SPEED = 1.15  # 계단을 내려갈 때 최고 속도에 곱한다
STAIR_DOWN_DECEL = 0.5  # 계단을 내려갈 때 DECEL_GROUND에 곱한다
# 오르막 방향 속력(m/s)이 이보다 작으면 계단을 오르내리는 것이 아니라 옆걸음으로 친다
SLOPE_MIN_SPEED = 0.05
STAIR_HOP_WINDOW = 0.25  # 오르다 착지하고 이 시간(초) 안에 다시 뛰면 다음 착지까지 안 느려짐
STAIR_FALL_BACK = 3.0  # 계단을 오르다 넘어지면 오르막 반대로 밀려 내려가는 거리(m)
STAIR_FALL_BACK_TIME = 0.5  # 그 거리를 밀려 내려가는 시간(초)
STAIR_FALL_TEXT = "으악!"  # 굴러떨어질 때 말풍선
STAIR_FALL_TEXT_TIME = 1.0  # 그 말풍선이 떠 있는 시간(초)
STAIR_SHAKE_TIME = 0.3  # 굴러떨어질 때 화면이 흔들리는 시간(초)
SCREEN_SHAKE_PX = 14  # 화면 흔들림의 처음 위아래 폭(px). 점점 줄어든다
SCREEN_SHAKE_HZ = 22  # 화면이 위아래로 흔들리는 빠르기(Hz)

# ---------------------------------------------------------------- 계단 앞면 / 가림선 (렌더링)
RISER_MAX_DIST = 16.0  # 앞면과 가림선은 이 거리(m) 안에서만 계산한다
RISER_STRIP_W = 8  # 앞면을 그리는 세로 띠 폭(px)
RISER_NEAR_COUNT = 8  # 가까운 이 개수의 앞면까지만 텍스처로 그린다. 더 먼 계단은 사각형 하나
RISER_MIN_PX = 2  # 화면 높이가 이보다 낮은 앞면은 그리지 않는다 (가림선은 갱신)
STAIR_RISERS_TEXTURED = True  # False면 앞면을 단색 사각형으로 그린다
RISER_COLOR = (154, 160, 171)  # 앞면 텍스처가 없을 때(또는 단색일 때)의 색
RISER_NOSING_COLOR = (255, 210, 63)  # 텍스처가 없을 때 앞면 위쪽에 두르는 노란 띠
RISER_NOSING_RATIO = 0.25  # 노란 띠가 앞면 높이에서 차지하는 비율
BOARD_CUT_STEP_PX = 4  # 계단에 가린 빌보드 아래를 자르는 높이 단위(px). 같으면 묶어 그린다
# manifest에 아직 없는 새 그림이 있는 폴더 (읽기만 한다)
NEW_RESOURCE_DIR = os.path.join(ASSET_ROOT, "resource", "newresource")

# ---------------------------------------------------------------- 골인 벽
GOAL_WALL_SIDE_LENGTH = 3  # 끝벽 조각이 없는 스테이지에서 화장실 타일로 바꾸는 마지막 양옆 벽(m)

# ---------------------------------------------------------------- 에스컬레이터 / 무빙워크
ESC_PUSH = 2.0  # 에스컬레이터가 태워 나르는 속도(m/s). 올라가는 쪽(+x)이면 그대로, 내려오면 반대
MOVING_PUSH = 1.5  # 무빙워크가 태워 나르는 속도(m/s)
ESC_ANIM_FPS = 8  # 에스컬레이터 디딤판 그림이 넘어가는 속도(칸/초)
ESC_STEP_COLOR = (74, 80, 92)  # tex_esc_step이 없을 때의 디딤판 색
ESC_ANNOUNCE_SPEED = 1.0  # 탄 채로 이보다 빠르게(m/s) 칸에 들어서면 안내 방송 (라인마다 한 번)
ESC_ANNOUNCE_TIME = 2.0  # 안내 방송 말풍선이 떠 있는 시간(초)
ESC_ANNOUNCE_TEXT = "에스컬레이터에서\n걷거나 뛰지 마세요"
MOVING_ANNOUNCE_TEXT = "무빙워크에서는\n걷지 마세요"
ESC_STANDER_WAIT_DIST = 2.0  # 플레이어가 라인 입구에서 이 거리(m) 안이면 선 사람은 끝에서 기다린다
ESC_STANDER_BREATH_PERIOD = 1.2  # 선 사람이 숨 쉬는 2칸 그림이 한 바퀴 도는 시간(초)
ESC_CLOSED_PROP_OFFSET = 0.3  # 멈춘 에스컬레이터 가림막이 라인 입구에서 안쪽으로 들어서는 거리(m)

# ---------------------------------------------------------------- 가짜 골인 (Stage 3)
FAKE_GOAL_STUN = 1.5  # 청소 중인 문 앞에 닿았을 때 멈추는 시간(초). 게이지는 계속 오른다
SHUTTER_DELAY = 0.5  # 그 뒤 셔터가 열리기까지의 시간(초)
SHUTTER_SHAKE = 0.6  # 셔터가 열릴 때 화면이 흔들리는 시간(초)
FAKE_GOAL_SPEECH_TEXT = "지금 청소 중이에요~\n반대편 화장실 쓰세요!"
FAKE_GOAL_SPEECH_TIME = 2.5  # 청소부 말풍선이 떠 있는 시간(초)
FAKE_CLEANER_DIST = 0.6  # 청소부가 청소 중인 문에서 앞으로 나와 서는 거리(m)
FAKE_SIGN_DIST = 1.5  # 청소 중 표지판이 문 앞에 서는 거리(m)
FAKE_DUST_TIME = 0.8  # 열린 셔터 앞에 먼지가 이는 시간(초)
FAKE_DUST_DIST = 0.3  # 그 먼지가 셔터에서 앞으로 떨어진 거리(m)
FAKE_DUST_HEIGHT = 1.0  # 먼지 그림의 월드 높이(m): 원래 크기(0.4m)로는 셔터 폭에 비해 작다
GOAL_BLINK_TIME = 0.5  # 목표가 바뀌면 "WC까지" 숫자가 깜빡이는 시간(초)
GOAL_BLINK_PERIOD = 0.125  # 그때 노랑·흰색이 한 번 바뀌는 간격(초)
GOAL_BLINK_COLOR = (255, 210, 63)

# ---------------------------------------------------------------- 머리 흔들림 / 1인칭 팔
HEAD_BOB_ENABLED = True  # 시작 값. F6으로 켜고 끈다 (꺼도 팔은 걸음에 맞춰 움직인다)
STEP_LENGTH_WALK = 0.9  # 걸을 때 한 걸음의 길이(m). 한 걸음마다 머리가 한 번 오르내린다
STEP_LENGTH_RUN = 1.4  # 달릴 때 한 걸음의 길이(m)
# 걸음걸이별 머리 흔들림: 위아래 폭(m)과 좌우 폭(px). strain은 긴장 단계(80%~)에서 움직일 때
BOB_AMP = {"walk": 0.03, "run": 0.06, "strain": 0.02}
BOB_SWAY_PX = {"walk": 6, "run": 10, "strain": 14}
BOB_BLEND_TIME = 0.15  # 걸음걸이가 바뀌거나 멈출 때 흔들림 폭이 새 값으로 옮겨 가는 시간(초)
ARMS_BASE_Y = 150  # 1인칭 팔 그림 중심의 y(px). 가로는 화면 가운데
ARMS_BOB_PX_PER_M = 400  # 머리가 1m 오르내릴 때 팔이 따라 움직이는 거리(px)
# 팔 시트 그림은 칸의 아래 끝이 곧 그림의 아래 끝이라, 걸음으로 팔이 올라오면 화면 아래가
# 비어 보인다. 그래서 시트 그림만 흔들림이 가장 클 때 올라오는 높이(px)만큼 내려 그린다
ARMS_SHEET_SINK_PX = max(BOB_AMP.values()) * ARMS_BOB_PX_PER_M
ARMS_FRAMES_PER_STEP = 2  # 걷기·달리기 팔 시트가 한 걸음에 넘어가는 칸 수 (4칸 시트면 두 걸음에 한 바퀴)
ARMS_IDLE_FPS = 1.5  # 서 있을 때 팔이 숨 쉬는 2칸 애니메이션의 속도(칸/초)
# 팔 그림이 manifest에 없을 때 대신 그리는 단색 팔: 흰 소매 위에 살색 손 사각형
ARMS_FALLBACK_SKIN = (242, 196, 155)  # #F2C49B
ARMS_FALLBACK_SLEEVE = (232, 232, 240)  # #E8E8F0
ARMS_FALLBACK_HAND_SIZE = (64, 72)  # 손 사각형의 폭·높이(px)
ARMS_FALLBACK_SLEEVE_W = 84  # 소매 폭(px). 화면 아래 끝에서 손 아래끝까지 이어진다
ARMS_POSE_BLEND_TIME = 0.08  # 단색 팔이 새 자세로 옮겨 가는 시간(초). 시트가 바뀔 때 손이 튀지 않게
# 시트별 단색 팔 자세(px): (화면 가운데에서 손 중심까지 가로 거리, ARMS_BASE_Y에서 손 중심까지 높이,
# 걸음마다 손이 오르내리는 폭, 둘째 칸에서 더하는 높이). 오르내림은 좌우 손이 엇갈린다.
# 마지막 값은 2칸 시트(숨쉬기·점프 내려오기·넘어져 누움)의 1번 칸에서만 쓰인다
ARMS_FALLBACK_POSES = {
    "arms_idle": (300, 0, 0, -4),
    "arms_walk": (300, 0, 18, 0),
    "arms_run": (270, 12, 34, 0),
    "arms_jump": (310, 70, 0, -24),
    "arms_hold": (90, -30, 6, 0),  # 두 손을 가운데로 모아 배를 잡는다
    "arms_fall": (380, -110, 0, -30),
}

# ---------------------------------------------------------------- 충돌 원기둥 (발 기준, m)
PLAYER_HEIGHT = 1.7  # 플레이어 몸 높이(m). 발(z)에서 이만큼 위까지가 충돌 원기둥이다
NPC_RADIUS = 0.37  # 관광객·전단지 알바·상사의 충돌 반지름(m)
NPC_HEIGHT = 1.8  # 위 세 명의 키(m). 점프 정점(약 0.79m)보다 높아 뛰어넘지 못한다
CROWD_RADIUS = 0.4  # 인파 속 한 사람의 충돌 반지름(m). 줄 하나(CROWD_LANE_MAX)를 몸으로 막는다
CROWD_HEIGHT = 2.2  # 인파의 키(m). 점프로 넘을 수 없다
# 승강장 장식 중 몸으로 막는 것: 그림 이름 → (충돌 반지름 m, 높이 m). 그림은 늘 보는 쪽을 향하는 판이라
# 어느 쪽에서 다가가도 같게 막히도록 원기둥으로 잡는다. 여기 없는 장식(표지판 등)은 지나갈 수 있다
SOLID_PROP_COLLIDERS = {
    # 분홍 기둥: 그림 폭(약 0.67m)의 절반. 천장까지 닿아 뛰어넘지 못한다
    "prop_pillar_pink": (0.34, 3.0),
    # 벤치: 그림 폭(약 1.68m)의 대부분을 덮는다. 앉는 자리 높이라 점프 정점(약 0.79m)에 못 미쳐 뛰어넘을 수 있다
    "prop_bench": (0.7, 0.45),
}
# 몸이 위 장식 안으로 파고들었을 때 밀려 나오는 최고 속도(m/s). 달리기(RUN_MAX)보다 조금 빨라서 달려와 부딪혀도
# 그 프레임에 바로 막히고, 벤치 위로 뛰다 깊이 내려앉으면 한 번에 순간이동하지 않고 몇 프레임에 걸쳐 밀려 난다
PROP_SHOVE_SPEED = RUN_MAX * 1.2

# ---------------------------------------------------------------- 참을성 게이지
GAUGE_MAX = 100.0
# 상승 속도(%/s)는 스테이지 데이터의 base_rate를 쓴다 (stage_data.py)
RUN_GAUGE_MULT = 1.6  # 달리는 동안 게이지 상승 배율
# 단계 경계값: 50 땀 / 80 긴장 / 95 한계 / 100 실패 (0~49는 평온)
STAGE_THRESHOLDS = (50, 80, 95, 100)
SWEAT_SPEED_MULT = 0.9  # 땀 단계(50%~)부터 이동 속도에 곱한다
GROWL_INTERVAL = (8.0, 12.0)  # 땀 단계부터 꾸르륵 소리 간격(초)의 범위

# ---------------------------------------------------------------- 장애물 공통
FALL_STOP_TIME = 1.0  # 달리다 부딪혀 넘어졌을 때 못 움직이는 시간(초)
FALL_GAUGE_ADD = 10.0  # 넘어질 때 게이지가 한 번에 오르는 양(%)
NPC_EXIT_SPEED = 1.0  # 볼일을 마친 NPC가 플레이어에게서 멀어지는 걸음 속도(m/s)
NPC_FADE_TIME = 0.5  # 걸어 나가며 서서히 사라지는 시간(초)

# ---------------------------------------------------------------- 관광객 / 전단지 / 상사
TOURIST_WANDER = 1.0  # 관광객이 선 자리에서 좌우로 서성이는 폭(한쪽으로 이만큼, m)
TOURIST_WANDER_SPEED = 0.5  # 관광객이 서성이는 속도(m/s)
TOURIST_STOP_TIME = 2.0  # 관광객에게 붙잡혀 멈추는 시간(초)
FLYER_TRIGGER_DIST = 6.0  # 플레이어가 이 거리(m) 안에 오면 전단지 알바가 가로막으러 온다
FLYER_SPEED = 1.5  # 전단지 알바가 플레이어의 y 쪽으로 다가서는 속도(m/s)
FLYER_SLOW_TIME = 3.0  # 전단지를 받고 느려지는 시간(초)
FLYER_SPEED_MULT = 0.5  # 전단지를 든 동안 이동 속도에 곱한다 (계단·땀 감속과 겹친다)
BOSS_TRIGGER_DIST = 10.0  # 상사가 이 거리(m) 안에서 "!"를 띄우고 걸어오기 시작한다
BOSS_EXCLAIM_TIME = 0.5  # "!"가 떠 있는 시간. 이 동안 상사는 제자리에 서 있다
BOSS_SPEED = 2.7  # 경고 뒤 상사가 플레이어를 향해 걸어오는 속도(m/s)
BOSS_STOP_TIME = 1.5  # 상사의 잔소리 때문에 멈추는 시간(초)
BOSS_GAUGE_ADD = 15.0  # 상사를 만났을 때 게이지가 오르는 양(%)
BOSS_SPEECH_TEXT = "김대리~ 잠깐만!"  # 말풍선 대사 (기획서)

# ---------------------------------------------------------------- 새 방해꾼 (수치·대사는 도감)
# "기본값"으로 적은 것은 도감에 없어 정한 값이다
NPC_SPEECH_TIME = 1.5  # 알아보고 건네는 말풍선이 떠 있는 시간(초). 기본값
SIGHT_SAMPLE_STEP = 0.2  # 벽에 가렸는지 볼 때 시선을 이 간격(m)으로 짚어 본다. 기본값
# 아는 친구: 알아보면 달려온다. 방향을 천천히 틀어서 마지막에 비키거나 기둥 뒤에 숨으면 놓친다
FRIEND_NOTICE_DIST = 12.0  # 이 거리(m) 안에서 플레이어가 보이면 알아본다
FRIEND_SPEED = 3.5  # 달려오는 속도(m/s)
FRIEND_TURN_RATE = 1.6  # 달리는 방향을 트는 빠르기(rad/s). 기본값
FRIEND_LOST_TIME = 0.3  # 벽에 가려 이 시간(초) 못 보면 포기한다. 기본값
FRIEND_CHAT_TIME = 2.5  # 붙잡혀 수다 떠는 시간(초)
FRIEND_GAUGE_ADD = 5.0  # 수다 때문에 오르는 게이지(%)
FRIEND_SPEECH_TEXT = "야!! 급해야!\n오랜만이다!"
# 역무원: 개찰구 곁에서 지켜보다가, 닫힌 칸을 뛰어넘는 것을 보면 붙잡는다
STAFF_SIGHT_DIST = 8.0  # 지켜보는 거리(m)
STAFF_SIGHT_ANGLE_DEG = 60.0  # 지켜보는 부채꼴의 폭(도)
STAFF_WATCH_TIME = 3.0  # 지켜보는 시간(초). 이어서 딴 데를 본다. 기본값
STAFF_AWAY_TIME = 2.0  # 딴 데를 보는 시간(초). 기본값
STAFF_GRAB_TIME = 2.0  # 붙잡혀 멈추는 시간(초)
STAFF_SPEECH_TEXT = "고객님!\n넘어가시면 안 돼요!"
# 아는 동료: 옆에 붙어 같이 걷는다. 달려서 떨쳐 낼 수 있고, 정면으로 부딪히면 커피를 받는다
COWORKER_NOTICE_DIST = 6.0  # 이 거리(m) 안에 오면 말을 걸며 붙는다. 기본값
COWORKER_SPEED = 3.0  # 곁을 따라오는 최고 속도(m/s). 기본값
COWORKER_SIDE_GAP = 0.9  # 플레이어 옆으로 이만큼(m) 떨어져 걷는다. 기본값
COWORKER_FOLLOW_TIME = 5.0  # 같이 걷는 시간(초)
COWORKER_SLOW_MULT = 0.7  # 같이 걷는 동안 플레이어 이동 속도에 곱한다
COWORKER_SHAKE_SPEED = 4.5  # 이 속도(m/s) 이상으로 COWORKER_SHAKE_TIME 동안 달리면 떨쳐 낸다
COWORKER_SHAKE_TIME = 2.0
COWORKER_GAUGE_ADD = 10.0  # 커피를 받으면 오르는 게이지(%)
# 정면 충돌: 이 속도(m/s) 이상이고, 가는 방향과 동료 쪽의 각도 코사인이 이 값(약 45°) 이상
COWORKER_HEAD_ON_SPEED = 1.0  # 기본값
COWORKER_HEAD_ON_COS = 0.7  # 기본값
COWORKER_SPEECH_TEXT = "김대리님!\n커피 한 잔 하실래요?"
# 도움을 청하는 사람: 벽가에 앉아 있고 길을 막지 않는다. 곁에서 멈추면 동전을 건넨다 (한 번)
HELP_DIST = 1.2  # 이 거리(m) 안에서
HELP_STOP_TIME = 1.0  # 이 시간(초) 멈춰 서면
HELP_GAUGE_DROP = 8.0  # 게이지가 이만큼(%) 내려간다
HELP_STILL_SPEED = 0.3  # 속도(m/s)가 이보다 낮으면 멈춰 선 것으로 본다. 기본값
HELP_SPEECH_DIST = 4.0  # 이 거리(m) 안에 오면 말을 건다. 기본값
HELP_SPEECH_TEXT = "조금만 도와주세요…"
# 폰 보는 직장인: 앞을 안 보고 걷다가 갑자기 방향을 바꾼다
PHONE_SPEED = 0.8  # 걷는 속도(m/s)
PHONE_TURN_PERIOD = 3.0  # 방향을 바꾸는 간격(초)
PHONE_ROAM_RADIUS = 2.0  # 처음 자리에서 이 거리(m) 넘게 벗어나면 되돌아온다. 기본값
PHONE_STOP_TIME = 1.0  # 부딪히면 멈추는 시간(초)
PHONE_SPEECH_TEXT = "아, 죄송…"
# 장바구니 할머니: 수레까지 폭 1.2 m로 좁은 통로를 막으며 천천히 걷는다
GRANNY_RADIUS = 0.6  # 폭 1.2 m의 절반
GRANNY_SPEED = 0.6  # 걷는 속도(m/s)
GRANNY_WALK_RANGE = 2.5  # 처음 자리 앞뒤(x)로 이 거리(m)를 오간다. 기본값
GRANNY_STOP_TIME = 1.5  # 부딪히면 멈추는 시간(초)
GRANNY_SPEECH_TEXT = "젊은 사람이\n조심해야지!"

# ---------------------------------------------------------------- 인파
CROWD_LANE_MAX = 1.25  # 한 사람이 맡는 줄 폭의 최대(m). 통로가 더 넓으면 사람을 늘린다
CROWD_GAP_PERIOD = 3.0  # 틈이 열렸다 닫히는 한 주기(초)
CROWD_GAP_OPEN_TIME = 1.8  # 한 주기 중 틈이 열려 있는 시간(초). 주기의 끝에 온다
CROWD_GAP_EASE = 0.3  # 틈이 벌어지고 닫힐 때 사람이 움직이는 시간(초)
CROWD_GAP_SHIFT = 0.8  # 틈이 열릴 때 그 줄 사람이 옆으로 비켜서는 거리(m)
CROWD_WALL_MARGIN = 0.25  # 비켜선 사람의 몸 중심이 벽에서 떨어질 최소 거리(m)
# 틈이 닫히려는 순간 플레이어가 아직 그 사람 몸 안이면 닫기를 미뤄 주는 최대 시간(초). 0이면 미루지 않는다
CROWD_GAP_GRACE = 0.6

# ---------------------------------------------------------------- 행인 (같은 방향으로 걷는 배경 사람)
# 종류별 걸음 속도(m/s). 모두 걷기 최고 속도(WALK_MAX)보다 느려서 걷기만 해도 앞지른다
PEDESTRIAN_SPEEDS = {
    "commuter1": 1.5,  # 사무직 여성: 바쁜 걸음
    "commuter2": 1.7,  # 대학생: 가장 빠르다
    "commuter3": 1.2,  # 등산복 아저씨: 느긋하다
    "commuter4": 0.9,  # 폰을 보며 걷는 직장인: 느리다
    "commuter5": 0.7,  # 장바구니 할머니: 가장 느리다
}
PEDESTRIAN_STRIDE = 0.6  # 한 걸음(그림이 한 칸 넘어가는 동안) 나아가는 거리(m). 느리면 발도 천천히 바뀐다
PEDESTRIAN_WAKE_DIST = 20.0  # 플레이어가 뒤로 이 거리(m) 안에 오면 서 있던 행인이 걷기 시작한다
PEDESTRIAN_WALK_DISTANCE = 14.0  # 걷기 시작해 이만큼(m) 가면 그 자리에 선다 (벽에 막혀도 같다)
PEDESTRIAN_FADE_NEAR = 10.0  # 다 걸어 선 뒤 플레이어가 이 거리(m) 안이면 눈앞에서 사라지지 않고 서 있다
PEDESTRIAN_YIELD_DIST = 3.0  # 플레이어가 뒤로 이 거리(m) 안에 다가오면 옆으로 비켜 준다
PEDESTRIAN_YIELD_GAP = 0.9  # 비켜 줄 때 플레이어 줄과 벌려 두는 옆 간격(m): 두 몸 반지름 합 0.67 + 여유
PEDESTRIAN_YIELD_SPEED = 2.0  # 비켜 주는 옆걸음 속도(m/s)
PEDESTRIAN_BUMP_STOP_TIME = 0.6  # 행인과 부딪히면 이 시간(초)만 멈춘다 (넘어지지 않고, 게이지도 오르지 않는다)

# ---------------------------------------------------------------- 아이템 / 개찰구
ITEM_RADIUS = 0.5  # 아이템 충돌 원기둥의 반지름(m)
# 'high' 아이템 충돌 원기둥의 아래끝(m): 발이 HIGH_ITEM_NEED_Z보다 높이 떠야 머리(PLAYER_HEIGHT)가 닿는다
ITEM_HIGH_REACH_Z = HIGH_ITEM_NEED_Z + PLAYER_HEIGHT
ITEM_BOB_AMPLITUDE = 0.07  # 둥둥 뜨는 폭(m). 배치표 높이보다 아래로는 안 내려간다
ITEM_BOB_PERIOD = 1.4  # 한 번 오르내리는 시간(초)
ITEM_BREATH_GAUGE_DROP = 15.0  # 심호흡이 게이지에서 덜어 내는 양(%)
ITEM_GUM_FREEZE_TIME = 3.0  # 껌이 게이지 상승을 붙잡는 시간(초)
SHORTCUT_FADE = 0.15  # 지름길을 먹으면 화면이 하얗게 덮이는 시간(초). 걷히는 데도 같은 시간이 걸린다
SHORTCUT_FLASH_TIME = 2 * SHORTCUT_FADE  # 하얀 번쩍임 전체(덮이는 시간 + 걷히는 시간). 한가운데에서 옮긴다
SHORTCUT_LANDING_MARGIN = 0.5  # 지름길이 내려놓는 자리: 샛길 끝에서 이만큼(m) 안쪽
SHORTCUT_FORWARD_DIST = 13.3  # 옆 통로가 없는 스테이지의 지름길이 앞으로 보내는 거리(m)
GATE_RADIUS = 0.2  # 닫힌 개찰구 칸의 충돌 반지름(m): 칸 한가운데 선을 따라 뻗은 막대의 굵기
GATE_FRAMES = 2  # 개찰구 그림 한 장에 나란히 든 상태의 수: 왼쪽이 닫힌 칸, 오른쪽이 열린 칸

# ---------------------------------------------------------------- 판마다 새로 뽑는 배치 (행인·아이템)
# 켜면 판을 시작할 때마다(다시 하기 포함) 행인과 아이템 자리를 새로 뽑는다.
# 방해꾼·지형·기둥·개찰구는 배치표(stage_data.py) 그대로다. 끄면 행인·아이템도 배치표 자리다.
RANDOM_LAYOUT = True
# None이면 판마다 다른 배치가 나온다. 정수면 (값 + 스테이지 번호)로 뽑아 늘 같은 배치가 나온다
RANDOM_LAYOUT_SEED: int | None = None
LAYOUT_TRIES = 80  # 자리 하나를 이만큼 뽑아 보고, 다 안 맞으면 배치표의 원래 자리에 둔다
LAYOUT_START_GAP = 4.0  # 출발 자리에서 이만큼(m) 안쪽에는 아이템·행인을 놓지 않는다
LAYOUT_GOAL_GAP = 3.0  # 골인선보다 이만큼(m) 앞까지만 아이템을 놓는다
LAYOUT_PROP_MARGIN = 0.3  # 기둥·벤치 몸에서 더 벌려 두는 여유(m)
LAYOUT_DECO_GAP = 1.0  # 가림막·안내판 같은 바닥 장식에서 비워 두는 거리(m)
LAYOUT_LINE_STEP = 0.25  # 원래 자리에서 새 자리까지 벽을 살필 때 점을 찍는 간격(m)
LAYOUT_LANE_STEP = 0.5  # 행인이 걷는 줄을 살필 때 점을 찍는 간격(m)
LAYOUT_ITEM_SCATTER = 10.0  # 아이템을 원래 자리에서 앞뒤로 옮길 수 있는 폭(m)
LAYOUT_SHORTCUT_SCATTER = 3.0  # 지름길은 내려놓는 자리가 어긋나지 않게 조금만 옮긴다(m)
LAYOUT_ITEM_WALL_MARGIN = 0.7  # 아이템 한가운데에서 벽·계단·구역 가장자리까지 최소 거리(m)
LAYOUT_ITEM_OBSTACLE_GAP = 1.5  # 아이템과 방해꾼 사이 최소 거리(m)
LAYOUT_ITEM_GATE_GAP = 2.0  # 아이템과 개찰구 줄 사이 최소 거리(m)
LAYOUT_ITEM_SPACING = 3.0  # 아이템끼리 최소 거리(m)
LAYOUT_LANDING_GAP = 1.5  # 지름길이 내려놓는 자리와 방해꾼 사이 최소 거리(m). 원래 자리가 더 가까우면 그만큼만 요구한다
LAYOUT_WALKER_SCATTER = 5.0  # 행인이 걷기 시작하는 자리를 원래 자리에서 앞뒤로 옮길 수 있는 폭(m)
LAYOUT_WALKER_OBSTACLE_GAP = 0.9  # 행인이 걷는 줄과 방해꾼 사이 최소 거리(m)
LAYOUT_WALKER_GATE_GAP = 1.5  # 행인이 걷는 줄과 개찰구 줄 사이 최소 거리(m)
LAYOUT_WALKER_SPACING = 1.0  # 행인이 걷기 시작하는 자리끼리 최소 거리(m)

# ---------------------------------------------------------------- 이펙트 / 디버그
FX_FRAME_PERIOD = 0.12  # 이펙트 시트가 한 칸 넘어가는 시간(초)
NPC_HEAD_HEIGHT = 132  # 바닥에서 NPC 머리 꼭대기까지 (이펙트 위치 기준)
FX_HEAD_GAP = 6  # 머리 위에 띄우는 이펙트와 머리 사이 틈
# 1인칭에서 머리 위 표시(물음표·느낌표) 그림 아래끝의 높이(m): 위 두 값(px)을 월드 길이로 바꾼 것
FX_HEAD_Z = (NPC_HEAD_HEIGHT + FOOT_OFFSET + FX_HEAD_GAP) * SPRITE_M_PER_PX
# 상사가 화면 밖에서 다가올 때 띄우는 "!": 화면 왼쪽·오른쪽 끝에서 이만큼(px) 안쪽, 이 높이(px)에 고정한다
FX_EXCLAIM_MARGIN = 60
FX_EXCLAIM_Y = 400
FX_HUD_SCALE = 2  # 화면에 붙는 "!"와 말풍선 그림의 확대 배율 (정수 배율이라 흐려지지 않는다)
FX_SPEECH_Y = 560  # 말풍선 그림 중심의 y(px). 가로는 화면 가운데 (위쪽 진행 바 아래)
FX_SPEECH_TEXT_OFFSET = (0, 4)  # 말풍선 그림 중심에서 대사 글자까지의 어긋남 (확대 전 px)
FX_SPEECH_TEXT_SIZE = 22  # 대사 글자 크기. 11의 배수라 또렷하고, FX_HUD_SCALE배 키운 말풍선 한 줄에 들어간다
FX_SPEECH_TEXT_COLOR = (40, 40, 48)  # 말풍선은 밝은 바탕이라 어두운 글자
FX_SPEECH_LINE_GAP = 26  # 두 줄 대사의 줄 간격(화면 px)
DEBUG_BB_COLOR = (255, 64, 64)  # B 키로 켜는 충돌 원 색

# ---------------------------------------------------------------- 디버그 미니맵 (M) / FPS (F7)
MINIMAP_CELL_PX = 8  # 격자 한 칸을 미니맵에서 그리는 크기(px)
MINIMAP_VIEW_COLS = 36  # 플레이어 둘레로 보여 주는 가로 칸 수 (세로는 지도 전체)
MINIMAP_MARGIN = 16  # 화면 오른쪽 아래 모서리에서 떨어진 거리(px)
MINIMAP_FLOOR_COLOR = (28, 28, 38)
MINIMAP_STAIRS_COLOR = (64, 52, 40)
MINIMAP_PLAYER_COLOR = (255, 210, 63)
MINIMAP_PLAYER_PX = 3  # 플레이어 점 반지름(px)
MINIMAP_OBJECT_COLOR = (90, 200, 255)  # 오브젝트 점 색
MINIMAP_OBJECT_PX = 2  # 오브젝트 점 반지름(px)
MINIMAP_VIEW_LINE = 2.0  # 바라보는 방향 선의 길이(칸)
MINIMAP_HEIGHT_LIFT = 12  # 바닥이 1 m 높을수록 미니맵 바닥색을 밝히는 양 (0~255)
MINIMAP_STRIPE_LIFT = 28  # 계단의 홀수 열을 더 밝히는 양
MINIMAP_ARROW_COLOR = (124, 196, 218)  # 에스컬레이터·무빙워크 칸의 미는 방향 화살표
MINIMAP_DEBUG_CELL_PX = 24  # F10 높이 디버그에서의 한 칸 크기(px)
MINIMAP_DEBUG_VIEW_COLS = 24  # F10에서 보여 주는 가로 칸 수
MINIMAP_HEIGHT_TEXT_SIZE = 11  # F10 높이 숫자 크기 (Galmuri11은 11의 배수가 또렷하다)
MINIMAP_HEIGHT_TEXT_COLOR = (255, 255, 255)
DEBUG_OCCLUSION_COLOR = (255, 0, 255)  # F10: 띠마다 계단 가림선에 찍는 점
DEBUG_OCCLUSION_DOT_PX = 3  # 그 점의 한 변(px)
FPS_LOG_INTERVAL = 1.0  # F7을 켜면 이 간격(초)마다 평균 FPS를 콘솔에 남긴다

# ---------------------------------------------------------------- 타이틀
# 타이틀 화면 "급해역 승강장". 위치는 디자인 좌표(1280×720, 왼쪽 위가 원점)이고
# 상자는 (x, y, w, h) = 왼쪽 위 모서리와 크기다. gfx.tl_rect / gfx.tl_center가 바꾼다.
TITLE_COLORS = {
    "bg": (29, 27, 58),
    "shadow": (13, 9, 34),  # 테두리·그림자
    "ceiling": (21, 18, 43),  # 천장, 바닥
    "wall": (33, 29, 68),
    "grout": (42, 37, 82),  # 벽 줄눈, 전동차 안 승객
    "cream": (255, 255, 220),
    "yellow": (255, 216, 62),
    "amber": (255, 170, 61),
    "orange": (255, 109, 63),
    "blue": (111, 205, 255),  # 땀방울
    "muted": (185, 179, 218),  # 조작 안내
    "dim": (143, 136, 184),  # 만든 사람 표기
    "ink": (26, 20, 48),  # 밝은 판 위의 글자
    "train": (58, 74, 134),
    "window": (255, 229, 140),
    "label": (90, 82, 128),  # 역 이름 영문, WC 표지판을 매단 줄
    "rust": (194, 64, 26),  # "화장실 ▶", PRESS SPACE의 그림자 글자
    "stripe": (201, 154, 26),  # 안전선 노란 칸 사이의 띠
    "door": (42, 53, 102),
    "seam": (27, 23, 53),  # 바닥 이음매
}
TITLE_BG_COLOR = TITLE_COLORS["bg"]  # #1D1B3A (설명·선택·결과 화면도 쓴다)
TITLE_WADDLE_SCALE = 2  # 타이틀에서만 허용되는 확대 배율
TITLE_BORDER = 4  # 테두리: shadow 색 상자를 칠하고 안쪽을 이만큼 들여 칠한다
TITLE_SHADOW = 6  # 그림자: 같은 크기의 shadow 색 상자를 (+6, +6)에 먼저 칠한다
TITLE_WIDE_SPACING = 3  # 넓은 자간(px): "GEUPHAE STN.", "BLADDER GAUGE"

# 시간(초). 움직임은 모두 두 값을 번갈아 하는 계단식이고, 주기의 앞 절반이 첫 값이다
TITLE_BLINK_CURSOR = 0.7  # 고른 메뉴 앞 "▶"의 깜박임 주기
TITLE_BLINK_PRESS = 1.1  # PRESS SPACE 깜박임 주기
TITLE_BLINK_GAUGE = 1.0  # 게이지 옆 "87%" 깜박임 주기
TITLE_BOB_PERIOD = 0.5  # 김급해가 0 ↔ TITLE_BOB_PX만큼 위로 오르내리는 주기
TITLE_BOB_PX = 6
TITLE_SHAKE_PERIOD = 0.25  # 좌우 -TITLE_SHAKE_PX ↔ +TITLE_SHAKE_PX 떨림 주기
TITLE_SHAKE_PX = 2
TITLE_DRIP = ((944, 250, 1.1, 0.0), (1186, 236, 1.3, 0.4))  # x, y, 주기, 지연
TITLE_DROP_FALL = 46  # 땀방울이 한 주기 동안 떨어지는 거리(px). 그동안 불투명도 255 → 0
TITLE_FLICKER_PERIOD = 3.2  # 형광등 하나가 깜박이는 주기
TITLE_FLICKER_DIM = 0.2  # 그 주기의 끝에서 어두워져 있는 시간
TITLE_FLICKER_ALPHA = 60  # 어두워졌을 때의 불투명도 (0~255)
TITLE_FLICKER_LIGHT = 2  # 깜박이는 형광등의 번호 (TITLE_LIGHT_XS에서 x = 790)
TITLE_ARROW_PERIOD = 0.8  # WC 표지판 "▶"가 0 ↔ TITLE_ARROW_SHIFT만큼 오른쪽으로
TITLE_ARROW_SHIFT = 6
TITLE_GAUGE = 87  # 타이틀 게이지 값 (게임과 같은 단계별 색 규칙)
TITLE_SCANLINES = True  # 화면 전체 주사선 효과

# 천장·벽·바닥
TITLE_CEILING = (0, 0, 1280, 64)
TITLE_CEILING_EDGE = (0, 64, 1280, 4)
TITLE_LIGHT_XS = (150, 470, 790, 1110)  # 형광등 상자의 왼쪽 x
TITLE_LIGHT_Y = 22
TITLE_LIGHT_SIZE = (150, 12)
TITLE_GLOW_SIZE = (190, 40)  # 형광등과 가운데가 같은 빛무리
TITLE_GLOW_ALPHA = 40
TITLE_WALL = (0, 68, 1280, 492)
TITLE_GROUT_STEP = 48  # 벽 타일 줄눈 간격(px, 가로·세로)
TITLE_GROUT_PX = 3
TITLE_WALL_BANDS = ((0, 452, 1280, 20, "orange"), (0, 472, 1280, 6, "yellow"))
TITLE_FLOOR = (0, 560, 1280, 160)
TITLE_SEAM_STEP = 96  # 바닥 세로 이음매 간격(px)
TITLE_SEAM_PX = 3
TITLE_SAFETY_LINE = (0, 556, 1280, 14)
TITLE_SAFETY_STRIPE = (28, 4)  # 노란 칸 28 px + 띠 4 px가 되풀이된다

# 역 이름판과 WC 표지판
TITLE_STATION_BOARD = (56, 96, 300, 96)
TITLE_STATION_ROWS = (128, 156, 175)  # 세 줄의 세로 가운데 y
TITLE_STATION_BADGE = 30  # "급" 동그라미의 지름 (가로 띠로 근사)
TITLE_STATION_GAP = 8  # 동그라미와 "급해역" 사이
TITLE_STATION_PAD = 12  # 셋째 줄 양 끝의 판 안쪽 여백
TITLE_STATION_SIZES = (18, 34, 13, 14)  # "급", "급해역", 영문, 셋째 줄
TITLE_WC_CORDS = ((1046, 64, 4, 40), (1194, 64, 4, 40))
TITLE_WC_BOARD = (1016, 104, 212, 58)
TITLE_WC_GAP = 12  # "WC", "▶", "120m" 사이
TITLE_WC_SIZES = (34, 30, 15)

# 왼쪽 전동차
TITLE_TRAIN_BODY = (-40, 250, 340, 300)
TITLE_TRAIN_BAND = (-40, 470, 344, 16)
TITLE_TRAIN_WINDOWS = ((14, 286, 96, 96), (136, 286, 96, 96))
TITLE_WINDOW_ALPHA = 215
TITLE_PASSENGERS = ((30, 318, 22, 64), (168, 326, 22, 56))
TITLE_TRAIN_DOOR = (254, 286, 30, 180)

# 로고·부제·메뉴
TITLE_LOGO_CENTER = (640, 218)  # 원본 크기 그대로 그린다
TITLE_LOGO_SHADOW = (6, 6)  # 어둡게 물들인 같은 로고를 이만큼 오른쪽 아래에 먼저
TITLE_SUBTITLE_Y = 352  # 부제 상자의 세로 가운데
TITLE_SUBTITLE_SIZE = 22
TITLE_SUBTITLE_PAD = (16, 6)  # 글자 둘레 여백 (좌우, 위아래)
TITLE_SUBTITLE_BORDER = 3
TITLE_SUBTITLE_SHADOW = 4
TITLE_MENU_BOX = (480, 404, 320, 112)
TITLE_MENU_SHADOW = 8
TITLE_MENU_ROW_GAP = 50
TITLE_MENU_SIZES = (28, 26)  # 고른 줄(굵게), 나머지 줄
TITLE_MENU_INDENT = 40  # 고르지 않은 줄은 "▶" 자리만큼 들여 쓴다

# 김급해와 말풍선
TITLE_WADDLE_FEET = (1067, 594)  # 발 가운데
TITLE_GROUND_SHADOW = (966, 584, 200, 20)
TITLE_GROUND_ALPHA = 180
TITLE_ELLIPSE_ROW_PX = 2  # 타원(땅 그림자, 동그라미)을 이 높이의 가로 띠로 근사
# 땀방울 모양: 방울 왼쪽 위에서 잰 (dx, dy, w, h) 네모들, 전체 10×16
TITLE_DROP_SHAPE = ((4, 0, 2, 4), (2, 4, 6, 4), (0, 8, 10, 6), (2, 14, 6, 2))
TITLE_BUBBLE_POS = (716, 240)
TITLE_BUBBLE_SIZE = 20
TITLE_BUBBLE_PAD = (14, 8)
TITLE_BUBBLE_SHADOW = 4
TITLE_BUBBLE_TAIL = 8  # 꼬리 = 이 크기 네모 두 개를 얼굴 쪽으로 계단처럼

# 아래쪽 HUD. 글자 위치의 y는 글자 줄의 위쪽 끝이다
TITLE_GAUGE_POS = (40, 624)  # "BLADDER GAUGE" 글자 줄의 왼쪽 위
TITLE_GAUGE_LABEL_SIZE = 15
TITLE_GAUGE_LABEL_GAP = 6  # 글자 줄 아래에서 게이지 틀까지
TITLE_GAUGE_PERCENT_SIZE = 22
TITLE_GAUGE_PERCENT_GAP = 12  # 게이지 틀 오른쪽 끝에서 "87%"까지
TITLE_PRESS_Y = 600
TITLE_PRESS_SIZE = 30
TITLE_PRESS_SHADOW = (4, 4)
TITLE_HINT_Y = 650
TITLE_HINT_SIZE = 17
TITLE_BEST_Y = 630
TITLE_BEST_SIZE = 18
TITLE_CREDIT_Y = 676
TITLE_CREDIT_SIZE = 14
TITLE_MARGIN = 40  # BEST·만든 사람 표기의 오른쪽 여백
TITLE_SCANLINE_STEP = 4
TITLE_SCANLINE_PX = 2
TITLE_SCANLINE_ALPHA = 36
TITLE_SCANLINE_COLOR = (0, 0, 0)
TEXT_CACHE_LIMIT = 128  # text.draw_still이 만들어 두는 글자 그림 수의 상한

# ---------------------------------------------------------------- 골인 / 결과
GOAL_RESULT_DELAY = 1.5  # 골인한 뒤 결과 화면이 뜨기까지(초). 그동안 문이 열려 있다
RESULT_INPUT_GUARD = 0.4  # 결과 화면이 뜬 직후 키를 무시하는 시간(초). 점프 연타가 곧장 재시작이 되지 않게
RESULT_CLEAR_BG_COLOR = (255, 224, 102)  # 성공: 노란 배경
RESULT_FAIL_BG_COLOR = (0, 0, 0)  # 실패: 검은 화면
SAVE_WARNING_Y = 110  # 결과 화면의 "저장하지 못했습니다" 글자의 세로 중심 y(px)
ENDING_TEXT_SIZE = 66  # 엔딩 화면의 한 줄. Galmuri11은 11의 배수 크기에서 또렷하다

# ---------------------------------------------------------------- 스테이지 선택
SELECT_HEADLINE_Y = 610  # 화면 제목의 세로 중심 y(px)
SELECT_HEADLINE_SIZE = 44
SELECT_CARD_W = 224  # 카드 한 장의 가로(px). 다섯 장이 가로 한 줄에 놓인다
SELECT_CARD_H = 300
SELECT_CARD_GAP = 20  # 카드 사이 간격(px)
SELECT_CARD_BOTTOM = 210  # 카드 아랫변의 y
SELECT_BORDER_PX = 8  # 고른 카드를 두르는 테두리 두께
# 카드 안 글자의 세로 중심: 카드 윗변에서 아래로 내려온 거리(px)
SELECT_NUMBER_DROP = 50
SELECT_NAME_DROP = 110
SELECT_RATE_DROP = 155
SELECT_BEST_LABEL_DROP = 215
SELECT_BEST_DROP = 250
SELECT_NUMBER_SIZE = 33
SELECT_TEXT_SIZE = 22
SELECT_HINT_Y = 110  # 조작 안내의 세로 중심 y
SELECT_ACCENT_COLOR = (255, 224, 102)  # 화면 제목과 고른 카드의 테두리
SELECT_CARD_COLOR = (253, 246, 227)  # 열린 카드: 크림색
SELECT_CARD_INK = TITLE_BG_COLOR
SELECT_LOCKED_COLOR = (62, 59, 94)  # 잠긴 카드
SELECT_LOCKED_INK = (160, 158, 188)
SELECT_HINT_COLOR = (253, 246, 227)

# ---------------------------------------------------------------- 게임 설명 (첫 화면 메뉴)
# HELP_*는 도움을 청하는 사람의 수치라서, 설명 화면은 GUIDE_*를 쓴다
GUIDE_HEADLINE_Y = 668  # 글자의 y는 모두 세로 중심(px)
GUIDE_HEADLINE_SIZE = 44
GUIDE_TITLE_SIZE = 33  # 목표 한 줄, 단 제목, 칸 이름
GUIDE_TEXT_SIZE = 22
GUIDE_FOOTER_Y = 38  # 쪽 번호와 조작 안내
GUIDE_ACCENT_COLOR = SELECT_ACCENT_COLOR
GUIDE_TEXT_COLOR = SELECT_HINT_COLOR  # 어두운 바탕 위의 글자
GUIDE_CARD_COLOR = SELECT_CARD_COLOR
GUIDE_CARD_INK = TITLE_BG_COLOR
GUIDE_TIP_COLOR = (176, 84, 24)  # 크림색 칸 위의 '피하는 법'
# 1쪽: 목표 한 줄, 왼쪽 단은 조작키, 오른쪽 단은 게이지 규칙
GUIDE_GOAL_Y = 600
GUIDE_SECTION_Y = 530  # 단 제목
GUIDE_ROW_TOP_Y = 462  # 첫 줄
GUIDE_ROW_GAP = 56
GUIDE_KEYS_LEFT = 80  # 왼쪽 단(키 이름 칸)의 왼쪽 끝
GUIDE_KEY_W = 150
GUIDE_KEY_H = 40
GUIDE_ACTION_LEFT = 255  # 키가 하는 일
GUIDE_RULES_LEFT = 670  # 오른쪽 단의 왼쪽 끝
# 2쪽: 아이템 카드를 가로로 나란히
GUIDE_ITEM_W = 360
GUIDE_ITEM_GAP = 30
GUIDE_ITEM_BOTTOM = 130
GUIDE_ITEM_TOP = 600
GUIDE_ITEM_SPRITE_Y = 470
GUIDE_ITEM_SPRITE_SCALE = 2  # 정수 배율이라 흐려지지 않는다
GUIDE_ITEM_NAME_Y = 320
GUIDE_ITEM_LINE_Y = 262  # 설명 첫 줄
GUIDE_ITEM_LINE_GAP = 36
GUIDE_ITEM_NOTE_Y = 88  # 카드 아래의 공통 안내
# 3쪽부터: 방해꾼 칸 (가로 GUIDE_COLUMNS개씩, 위에서 아래로)
GUIDE_COLUMNS = 2
GUIDE_CELL_W = 620
GUIDE_CELL_H = 180
GUIDE_CELL_GAP_X = 10
GUIDE_CELL_GAP_Y = 8
GUIDE_GRID_TOP = 630  # 첫 칸의 윗변
GUIDE_SPRITE_X = 82  # 칸 왼쪽 끝에서 그림 중심까지
GUIDE_CELL_TEXT_X = 165  # 칸 왼쪽 끝에서 글 왼쪽 끝까지
GUIDE_NAME_DROP = 32  # 아래 셋은 칸 윗변에서 내려온 거리
GUIDE_LINE_DROP = 80  # 설명 첫 줄
GUIDE_LINE_GAP = 32
GUIDE_TIP_DROP = 150

# ---------------------------------------------------------------- 일시정지 (ESC)
PAUSE_DIM_ALPHA = 0.6  # 멈춘 장면 위에 덮는 검은 막의 불투명도 (기획서)
PAUSE_TEXT = "일시정지 · ESC 계속 · Q 타이틀"
PAUSE_TEXT_SIZE = 33
PAUSE_TEXT_COLOR = (253, 246, 227)  # HUD 글자와 같은 크림색

# ---------------------------------------------------------------- HUD / 소리
SOUND_VOLUME = 0.8  # 전체 볼륨 0.0~1.0. sound.set_volume()으로 한 번에 바꾼다
BGM_VOLUME_RATIO = 0.5  # 배경음은 이 비율만큼 더 낮게 (효과음이 묻히지 않게)
HEARTBEAT_PERIOD = 1.0  # 심장박동 소리를 이어 붙이는 간격(초). 소리 파일 길이와 같다

# ---------------------------------------------------------------- 인트로 컷신
# 화면 위·아래 검은 띠의 높이(px). 자막과 안내 문구는 아래 띠 안에 놓인다
INTRO_LETTERBOX_H = 90
# 자막이 한 글자씩 나타나는 간격(초). 공백·문장부호도 한 글자로 센다
INTRO_CHAR_INTERVAL = 0.05
# 자막이 다 나온 뒤 컷이 머무는 최소 시간(초). 자막이 길면 컷이 이만큼 늘어난다
INTRO_LINE_HOLD = 1.5
INTRO_FLOOR_Y = 150  # 지하철 안 바닥선의 y (bg_train_inside 기준)
INTRO_SUBTITLE_SIZE = 28
INTRO_SUBTITLE_COLOR = (255, 255, 255)  # #FFFFFF
INTRO_SUBTITLE_MAX_LINES = 2
INTRO_SUBTITLE_LINE_HEIGHT = 34  # 두 줄일 때 줄 사이 간격(px)
INTRO_HINT_TEXT = "SPACE 다음 · ESC 건너뛰기"
INTRO_HINT_SIZE = 16
INTRO_HINT_COLOR = (136, 136, 136)  # #888888
# 안내 문구 자리: 오른쪽 아래 띠 안. (글자 오른쪽 끝 x, 글자 세로 중심 y)
INTRO_HINT_POS = (SCREEN_W - 20, 18)
# 배경 그림(bg_train_inside)이 없을 때 대신 그리는 윤곽선. 상자는 (왼쪽, 아래, 오른쪽, 위)
INTRO_FALLBACK_BG_COLOR = (0, 0, 0)
INTRO_FALLBACK_LINE_COLOR = (96, 96, 112)
INTRO_FALLBACK_WINDOWS = (
    (60, 450, 340, 590),
    (400, 450, 680, 590),
    (740, 450, 1020, 590),
)
INTRO_FALLBACK_POLES = (  # 손잡이 기둥: 바닥선에서 위쪽 띠까지
    (366, INTRO_FLOOR_Y, 374, SCREEN_H - INTRO_LETTERBOX_H),
    (706, INTRO_FLOOR_Y, 714, SCREEN_H - INTRO_LETTERBOX_H),
)
INTRO_FALLBACK_DOOR = (1090, INTRO_FLOOR_Y, 1190, 420)  # 오른쪽 끝의 문
# 컷이 시작할 때 검정에서 장면으로 밝아지는 시간(초)
INTRO_FADE_CUT = 0.3
# 마지막 컷이 끝나기 전, 장면이 검정으로 어두워지는 시간(초)
INTRO_FADE_OUT = 1.0
# 인트로가 끝나고 플레이에 들어갈 때 검정에서 밝아지는 시간(초)
INTRO_FADE_IN_PLAY = 0.5
INTRO_SWAY_AMPLITUDE = 2  # 달리는 열차의 위아래 흔들림 폭(px)
INTRO_SWAY_SPEED = 6.0  # 흔들림 속도(rad/s)
# 인트로의 캐릭터·이펙트 확대 배율. 정수 배율이라 흐려지지 않는다 (배경은 원래 크기)
INTRO_CHAR_SCALE = 2
# 인트로 캐릭터가 서는 가로 위치 (발 가운데 x)
INTRO_CHAR_X = {"player": 560, "commuter1": 360, "commuter2": 760, "commuter3": 960}
# 컷 2: 꾸르륵 소리, 머리 위 "!", 땀 흘리는 자세가 한꺼번에 시작하는 때 (컷이 시작된 뒤 초)
INTRO_REACT_AT = 0.5
INTRO_EXCLAIM_TIME = 0.5  # 컷 2: "!"가 깜박이며 떠 있는 시간(초)
INTRO_WADDLE_AT = 2.5  # 컷 2: 안절부절 못하는 자세로 바뀌는 때(초)
# 컷 3: 열차 흔들림이 서서히 줄어 완전히 멈추는 때(초). 열차가 선다
INTRO_SWAY_HALT_TIME = 2.5
