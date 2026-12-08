"""게임 설명 화면의 글과 그림 이름.

수치는 config.py 값으로 만들어서, 게임의 수치를 바꾸면 설명도 함께 바뀐다.
청소부(스테이지 3의 숨은 연출)는 일부러 넣지 않는다. 배경으로 걷는 행인도 방해꾼이 아니라서
방해꾼 칸에는 넣지 않고, 1쪽 게이지 규칙의 한 줄(부딪히면 잠깐 멈춤)로만 알린다.
"""

from dataclasses import dataclass

import config

# 땀·긴장·한계 단계가 시작하는 게이지 값(%). 마지막 값(실패)은 GAUGE_MAX를 쓴다
SWEAT_AT, STRAIN_AT, LIMIT_AT, _ = config.STAGE_THRESHOLDS


@dataclass(frozen=True)
class Entry:
    """아이템이나 방해꾼 한 칸."""

    sprite: str | None  # manifest의 그림 이름. None이면 그림 없이 글만
    name: str
    lines: tuple[str, ...]  # 만나거나 먹으면 생기는 일
    tip: str = ""  # 피하는 법 (방해꾼만)


# ---------------------------------------------------------------- 1쪽: 목표·조작키·게이지
GOAL_TEXT = f"게이지가 {config.GAUGE_MAX:g}%가 되기 전에 화장실 문까지!"

KEY_ROWS: tuple[tuple[str, str], ...] = (
    ("마우스", "방향 돌리기, 위아래 보기"),
    ("W · S", "앞으로 · 뒤로 걷기"),
    ("A · D", "왼쪽 · 오른쪽 옆걸음"),
    ("SHIFT", "누르는 동안 달리기"),
    ("SPACE", "점프"),
    ("ESC", "일시정지"),
)

GAUGE_RULES: tuple[str, ...] = (
    "가만히 있어도 계속 차오름",
    f"달리면 {config.RUN_GAUGE_MULT:g}배, 계단을 오르면 {config.STAIR_UP_GAUGE:g}배",
    f"{SWEAT_AT:g}%부터 배가 꾸르륵, 속도 {config.SWEAT_SPEED_MULT * 100:g}%",
    f"{STRAIN_AT:g}%부터 달릴 수 없고 몸이 흔들림",
    f"{LIMIT_AT:g}%부터 A · D 방향이 반대로",
    f"방해꾼과 빠르게 부딪히면 넘어짐 +{config.FALL_GAUGE_ADD:g}%",
    f"지나가는 시민과 부딪히면 {config.PEDESTRIAN_BUMP_STOP_TIME:g}초 멈춤",
)

# ---------------------------------------------------------------- 2쪽: 아이템
ITEMS: tuple[Entry, ...] = (
    Entry(
        "item_breath",
        "심호흡",
        ("참을성 게이지를", f"{config.ITEM_BREATH_GAUGE_DROP:g}% 줄여 줌"),
    ),
    Entry(
        "item_gum",
        "껌",
        (f"{config.ITEM_GUM_FREEZE_TIME:g}초 동안 게이지가", "저절로 차오르지 않음"),
    ),
    Entry("item_shortcut", "지름길", ("화면이 번쩍이며", "샛길 끝으로 순간이동")),
)

ITEM_NOTE = "아이템은 닿으면 바로 먹음 · 높이 뜬 것은 점프해야 닿음"

# ---------------------------------------------------------------- 3·4쪽: 방해꾼
_FIRST_PAGE: tuple[Entry, ...] = (
    Entry(
        "npc_tourist_front",
        "관광객",
        (
            "물음표를 띄우고 서성이다가",
            f"닿으면 길 묻느라 {config.TOURIST_STOP_TIME:g}초 붙잡음",
        ),
        "서성이는 반대쪽으로 지나가기",
    ),
    Entry(
        "npc_flyer_front",
        "전단지 나눔이",
        (
            "가까이 가면 앞을 막아섬",
            f"닿으면 {config.FLYER_SLOW_TIME:g}초 동안 "
            f"속도 {config.FLYER_SPEED_MULT * 100:g}%",
        ),
        "가까워지면 옆으로 확 비키기",
    ),
    Entry(
        "npc_boss_front",
        "상사",
        (
            "느낌표가 뜨면 걸어와 붙잡음",
            f"{config.BOSS_STOP_TIME:g}초 멈추고 "
            f"게이지 +{config.BOSS_GAUGE_ADD:g}%",
        ),
        "내가 더 빠르니 돌아서 피하기",
    ),
    Entry(
        "npc_friend_front",
        "친구",
        (
            "나를 알아보면 달려와 붙잡음",
            f"{config.FRIEND_CHAT_TIME:g}초 수다, "
            f"게이지 +{config.FRIEND_GAUGE_ADD:g}%",
        ),
        "막판에 비키거나 벽 뒤에 숨기",
    ),
    Entry(
        "npc_staff_front",
        "역무원",
        (
            "느낌표가 떠 있는 동안 지켜봄",
            f"그때 막힌 칸을 넘으면 {config.STAFF_GRAB_TIME:g}초 붙잡음",
        ),
        "열린 칸으로 가거나 안 볼 때 넘기",
    ),
    Entry(
        "npc_coworker_front",
        "직장 동료",
        (
            f"{config.COWORKER_FOLLOW_TIME:g}초 따라와 "
            f"걸음 속도 {config.COWORKER_SLOW_MULT * 100:g}%",
            f"정면으로 부딪히면 커피 +{config.COWORKER_GAUGE_ADD:g}%",
        ),
        f"{config.COWORKER_SHAKE_TIME:g}초 달려서 떨쳐 내기",
    ),
)

_SECOND_PAGE: tuple[Entry, ...] = (
    Entry(
        "npc_commuter1_front",
        "인파",
        (
            f"사람 벽, 닿으면 {config.CROWD_PUSH:g}m 밀려남",
            f"틈이 {config.CROWD_GAP_PERIOD:g}초마다 돌아가며 열림",
        ),
        "열리는 틈으로 지나가기",
    ),
    Entry(
        "npc_commuter4_front",
        "휴대전화 보며 걷는 사람",
        (
            f"{config.PHONE_TURN_PERIOD:g}초마다 갑자기 방향을 바꿈",
            f"부딪히면 {config.PHONE_STOP_TIME:g}초 멈춤",
        ),
        "거리를 두고 지나가기",
    ),
    Entry(
        "npc_commuter5_front",
        "수레 끄는 어르신",
        (
            "좁은 길을 앞뒤로 오가며 막음",
            f"부딪히면 {config.GRANNY_STOP_TIME:g}초 멈춤",
        ),
        "수레가 넓으니 크게 비키기",
    ),
    Entry(
        "npc_commuter2_front",
        "에스컬레이터에 선 사람",
        ("에스컬레이터에 서서 실려 감", "좁은 줄이라 앞지를 수 없음"),
        "급하면 옆 계단으로 가기",
    ),
    Entry(
        "npc_beggar_front",
        "도움을 청하는 사람",
        (
            "벽가에 앉아 있고 길은 안 막음",
            f"곁에 {config.HELP_STOP_TIME:g}초 멈추면 "
            f"게이지 -{config.HELP_GAUGE_DROP:g}%",
        ),
        "그냥 지나가도 괜찮음",
    ),
    Entry(
        None,
        "공통 규칙",
        (
            "사람은 점프로 넘을 수 없음",
            f"빠르게 부딪히면 넘어짐 +{config.FALL_GAUGE_ADD:g}%",
        ),
        "옆으로 비켜 가기",
    ),
)

OBSTACLE_PAGES: tuple[tuple[Entry, ...], ...] = (_FIRST_PAGE, _SECOND_PAGE)
