"""스테이지별 원본 데이터: 통로 구간과 배치표. 밸런스 수치는 config.py에 둔다.

좌표는 위에서 내려다본 월드 (x, y) m 단위이고, 1칸 = 1m이다. 스테이지는 +x 방향으로 나아간다.
+x를 볼 때 +y가 왼쪽이다. 그래서 구간의 y1 줄이 왼벽, y0 - 1 줄이 오른벽이다.

이 파일은 데이터만 적는다. 격자 지도와 오브젝트 배치로 바꾸는 일은 stage.py가 맡는다.
"""

import math
from typing import Any

import config

# ---------------------------------------------------------------- 배치표 이름
TOURIST = "tourist"  # 관광객: 길을 묻는다 (멈춤)
FLYER = "flyer"  # 전단지 나눔이: 느려짐
BOSS = "boss"  # 상사: 경고 뒤 걸어와 붙잡는다
CROWD = "crowd"  # 인파: 통로를 가로막고, 주기적으로 한 자리가 비켜선다
FRIEND = "friend"  # 친구: 알아보고 달려와 수다를 건다
STAFF = "staff"  # 역무원: 개찰구를 지켜보다가 뛰어넘으면 붙잡는다
COWORKER = "coworker"  # 동료: 옆에 붙어 함께 걷는다
HELP_SEEKER = "help_seeker"  # 도움을 청하는 사람: 앞에 멈춰 서면 돕는다
PHONE_WALKER = "phone_walker"  # 휴대전화를 보며 걷는 사람: 갑자기 방향을 바꾼다
CART_GRANNY = "cart_granny"  # 수레를 끄는 어르신: 좁은 통로를 천천히 막는다
ESC_STANDER = "esc_stander"  # 에스컬레이터에 서서 타는 사람

BREATH = "breath"  # 심호흡: 게이지를 덜어 낸다
GUM = "gum"  # 껌: 잠깐 게이지 상승을 붙잡는다
SHORTCUT = "shortcut"  # 지름길: 옆 통로로 앞질러 간다

ITEM_FLOOR = "floor"  # 바닥에 놓인 아이템
ITEM_HIGH = "high"  # 높이 떠 있어 점프해야 닿는 아이템

SIDE_LEFT = "left"  # 옆 통로·표지판이 왼벽(y1 줄) 쪽
SIDE_RIGHT = "right"  # 오른벽(y0 - 1 줄) 쪽
WALL_LEFT = "wall_left"  # 장식을 왼벽에 붙인다

TEX_WALL_SIGN_WC = "tex_wall_sign_wc"  # 화장실 안내 표지판 벽
TEX_DOOR_WC = "tex_door_wc"  # 골인 문
TEX_DOOR_WC_CLEANING = "tex_door_wc_cleaning"  # 청소 중인 가짜 골인 문
TEX_WC_TILE = "tex_wc_tile"  # 화장실 타일 벽 (골인 벽)
TEX_SHUTTER = "tex_shutter"  # 가짜 골인 뒤에 열리는 셔터

PROP_ESC_CLOSED = "prop_esc_closed"  # 멈춘 에스컬레이터 입구의 가림막 (지나갈 수 있다)
PROP_CLEANING_SIGN = "prop_cleaning_sign"  # 청소 중 안내판 (지나갈 수 있다)

# ---------------------------------------------------------------- 스테이지 1: 한산한 아침 역
STAGE1: dict[str, Any] = {
    "name": "한산한 아침 역",
    "length": 92,
    "goal_x": 89,
    "player_start": (2.5, 3.5, 0.0),
    "base_rate": 1.0,
    "segments": [
        (0, 24, 0, 7, "tex_wall_tile", "tex_psd_panel", "normal", 0, 0),
        (24, 30, 0, 8, "tex_wall_tile", "tex_wall_tile", "normal", 0, 0),
        (30, 50, 0, 9, "tex_wall_ad", "tex_wall_tile", "normal", 0, 0),
        (50, 60, 5, 9, "tex_wall_stairs", "tex_wall_stairs", "stairs", 0, 4),
        (60, 90, 2, 8, "tex_wall_tile", "tex_wall_ad", "normal", 4, 4),
    ],
    # 계단 옆 에스컬레이터 (비어 있다: 높이와 꼭대기 가림을 보여 주는 첫 계단)
    "ramps": [("esc_up", 50, 60, 8, 9, config.ESC_PUSH)],
    "blocks": [(50, 60, 7, 8, "tex_wall_escalator")],
    "pillars": [(40, 3), (40, 6)],
    "wall_signs": [(18, "left"), (44, "right"), (75, "left")],
    "goal_door": (90, 5),
    "gates": [{"x": 27, "lanes": 4, "open_lanes": [1, 2], "height": 0.5}],
    "obstacles": [
        ("tourist", 12, 3.5),
        ("flyer", 36, 6),
        ("friend", 46, 2),
        ("tourist", 64, 5),
    ],
    # 행인 (이름, x, y): 같은 방향(+x)으로 걸어가는 배경 사람이다 (설명은 스테이지 2의 표 위).
    # 한산한 아침 역이라 가장 적게 둔다. 걷는 줄(x ~ x + 14)이 개찰구(x=27)와 계단(x=50)에
    # 닿지 않게 놓았다
    "pedestrians": [
        # 승강장: 개찰구 앞에서 끝나게 둔다. 관광객(y=3.5)·심호흡(y=5.5)을 비켜 간다
        ("commuter1", 8.0, 1.0),
        ("commuter3", 10.5, 6.45),
        # 개찰구 뒤 대합실: 기둥 칸(x=40, y 3·6)을 비킨 줄로 걷는다
        ("commuter2", 29.5, 1.0),
        ("commuter4", 31.0, 4.6),
        # 윗층: 두 번째 관광객(x=64, y=5) 줄을 비켜 간다
        ("commuter5", 62.0, 3.0),
        ("commuter1", 70.0, 5.0),
    ],
    "items": [
        ("breath", 16, 5.5, "high"),
        ("breath", 78, 6.5, "high"),
    ],
}

# ---------------------------------------------------------------- 스테이지 2: 출근 러시아워
STAGE2: dict[str, Any] = {
    "name": "출근 러시아워",
    "length": 150,
    "goal_x": 147,
    "player_start": (2.5, 3.0, 0.0),  # x, y, yaw
    "base_rate": 1.4,
    # x0, x1, y0, y1, 왼벽(y1쪽) 텍스처, 오른벽(y0쪽) 텍스처, 바닥, x0 쪽 높이, x1 쪽 높이(m)
    "segments": [
        # 승강장: 왼쪽은 난간 너머 바깥 풍경, 오른쪽은 스크린도어 (오른벽 무늬는 wall_runs)
        (0, 40, 0, 6, "tex_rail", "tex_psd_panel", "normal", 0, 0),
        (40, 46, 0, 8, "tex_wall_tile", "tex_wall_tile", "normal", 0, 0),  # 개찰구
        (46, 70, 0, 8, "tex_wall_ad", "tex_wall_tile", "normal", 0, 0),  # 대합실
        # 계단: 좁음. 20칸 동안 4m 올라간다
        (70, 90, 1, 6, "tex_wall_stairs", "tex_wall_stairs", "stairs", 0, 4),
        # 윗층 통로 (x=148이 끝벽)
        (90, 148, 0, 7, "tex_wall_tile", "tex_wall_ad", "normal", 4, 4),
    ],
    # 지름길 옆 통로 (y 7~9)
    "side_passage": {"x0": 108, "x1": 121, "y_side": "left", "width": 2},
    "pillars": [(55, 2), (55, 5), (100, 2), (130, 5)],  # 1칸 기둥 벽 (격자 칸 좌표)
    # 벽 무늬 덧씌우기 (방향, x0, x1, 무늬): [x0, x1) 칸에 무늬를 x0 칸부터 차례로 되풀이해 깐다.
    # 오른벽은 보는 쪽에서 왼쪽이 x가 큰 쪽이라, 그림 한 장을 칸으로 나눈 무늬(쌍문·이름판)는
    # 화면에서 왼쪽 조각이 x가 큰 칸에 오도록 적는다 (그래서 x 순서로는 r → l, 3 → 2 → 1)
    "wall_runs": [
        # 승강장 오른벽 스크린도어: 화면에서 [문 l][문 r][패널]이 되풀이된다 (패널은 x % 3 == 2).
        # x < 12는 열차가 서 있다. 마지막 칸(39)은 구간 기본 무늬(패널)로 둔다
        ("right", 0, 12, ("tex_psd_train_r", "tex_psd_train_l", "tex_psd_panel")),
        ("right", 12, 17, ("tex_psd_door_r", "tex_psd_door_l", "tex_psd_panel")),
        # 역 이름판: 3칸짜리 한 장 (화면에서 왼쪽부터 1, 2, 3 = x 19, 18, 17)
        (
            "right",
            17,
            20,
            ("tex_station_sign_3", "tex_station_sign_2", "tex_station_sign_1"),
        ),
        ("right", 20, 39, ("tex_psd_panel", "tex_psd_door_r", "tex_psd_door_l")),
        # 화장실 입구 양옆 벽 (끝벽 바로 앞 3칸)
        ("left", 145, 148, ("tex_wc_tile",)),
        ("right", 145, 148, ("tex_wc_tile",)),
    ],
    # 끝벽 (마지막 구간 x1 줄): 7칸짜리 한 장 그림을 보이는 대로 왼쪽부터 적는다.
    # 네 번째가 골인 문 칸이다 (goal_door 와 같은 칸)
    "end_wall": (
        "tex_wc_end_1",
        "tex_wc_end_2",
        "tex_wc_end_3",
        TEX_DOOR_WC,
        "tex_wc_end_5",
        "tex_wc_end_6",
        "tex_wc_end_7",
    ),
    # tex_wall_sign_wc 로 바꿀 칸
    "wall_signs": [(30, "left"), (60, "right"), (95, "left"), (125, "right")],
    # 끝벽 가운데 칸을 tex_door_wc 로. 플레이어 x ≥ goal_x 면 골인
    "goal_door": (148, 3),
    # 개찰구 목록. 닫힌 칸은 점프로 넘기
    "gates": [{"x": 42.5, "lanes": 4, "open_lanes": [3], "height": 0.5}],
    "obstacles": [
        ("tourist", 17, 3.0),
        ("flyer", 30, 4.0),
        ("staff", 45, 7.6, {"watch_yaw": math.pi, "away_yaw": 0.0}),
        ("boss", 55, 4.0),
        ("coworker", 63, 2.0),
        ("crowd", 78, None, 4),  # 계단 폭 전체를 4명이 막음
        ("help_seeker", 94, 6.4),
        ("tourist", 98, 3.5),
        ("flyer", 117, 2.5),
        ("crowd", 127, None, 3),
        ("phone_walker", 132, 3.5),
        ("cart_granny", 140, 4.0),
    ],
    # 승강장 기둥·벤치 (그림 이름, x, y): 몸으로 막는 장식이다. 이름은 config.SOLID_PROP_COLLIDERS의
    # 키이고, 크기(충돌 원기둥)도 거기서 정한다. 기둥은 통로 가운데에서 왼쪽으로 조금 비킨 줄(y 3.7)에
    # 8칸마다 세워, 시작 줄(y 3.0)로 곧장 달리면 스치지 않고 지나간다. 벤치는 그 사이사이 왼벽(y=6)에
    # 붙여 둔다. 어느 x에서도 오른쪽으로 3m 넘는 길이 비어 있어서 돌아가는 길이 늘 있다
    "props": [
        ("prop_pillar_pink", 18, 3.7),
        ("prop_bench", 23, 5.35),
        ("prop_pillar_pink", 26, 3.7),
        ("prop_bench", 31, 5.35),
        ("prop_pillar_pink", 34, 3.7),
    ],
    # 행인 (이름, x, y): 장애물이 아니라 같은 방향(+x)으로 걸어가는 배경 사람이다.
    # 이름은 config.PEDESTRIAN_SPEEDS의 키이고, 그림은 npc_<이름>_back(없으면 _front)이다.
    # x는 걷기 시작하는 자리, y는 걷는 줄이다. 플레이어가 뒤로 20m 안에 오면 걷기 시작해 14m 가서
    # 서고, 플레이어에게서 10m 넘게 떨어지면 사라진다. 기둥 칸과 옆 통로 입구를 피해 놓았고,
    # 구간 끝(개찰구·계단·두 번째 인파) 앞에서 서게 14m를 맞췄다
    "pedestrians": [
        # 승강장: 개찰구(x=42.5) 앞에서 끝나게 둔다. 벤치(y 5.35)와 기둥(y 3.7) 곁을 지나는 사람은
        # y 3.0 이하 줄로 걷게 한다 (걷는 줄이 그 둘에 걸리면 장식에 밀려 돌아가게 된다)
        ("commuter1", 9.0, 1.0),
        ("commuter3", 12.0, 2.5),
        ("commuter4", 21.0, 1.2),
        ("commuter2", 24.0, 2.0),
        ("commuter5", 26.5, 3.0),
        # 대합실: 기둥(55, 2)·(55, 5) 줄과 상사 줄(y=4)을 비켜 간다
        ("commuter2", 45.0, 7.0),  # 열린 개찰구 칸(y 6~8)으로 나온 사람
        ("commuter1", 48.0, 1.0),
        ("commuter3", 52.0, 6.8),
        ("commuter4", 56.0, 4.0),  # 계단(x=70) 앞에서 끝난다
        # 윗층 통로: 두 번째 인파(x=127) 앞에서 끝나게 둔다
        ("commuter5", 92.0, 5.8),
        ("commuter1", 95.0, 1.0),
        ("commuter3", 104.0, 5.0),
        ("commuter2", 106.0, 1.2),
        ("commuter4", 110.0, 6.2),
    ],
    "items": [  # kind, x, y, h ('floor' | 'high' = 점프해야 닿음)
        ("breath", 19, 4.5, "high"),
        ("gum", 59, 6.5, "floor"),
        ("breath", 101, 1.5, "high"),
        ("shortcut", 108, None, "floor"),
    ],
    "deco": [("prop_stairs_sign", 69, "wall_left")],
}

# ---------------------------------------------------------------- 스테이지 3: 청소 중입니다!
STAGE3: dict[str, Any] = {
    "name": "청소 중입니다!",
    "length": 198,
    "goal_x": 195,
    "player_start": (2.5, 3.0, 0.0),
    "base_rate": 1.5,
    "segments": [
        (0, 26, 0, 6, "tex_wall_tile", "tex_psd_panel", "normal", 0, 0),
        (26, 32, 0, 8, "tex_wall_tile", "tex_wall_tile", "normal", 0, 0),
        (32, 52, 0, 8, "tex_wall_ad", "tex_wall_tile", "normal", 0, 0),
        (52, 62, 0, 5, "tex_wall_stairs", "tex_wall_stairs", "stairs", 0, 4),
        (62, 98, 1, 7, "tex_wall_tile", "tex_wall_ad", "normal", 4, 4),
        (98, 118, 1, 4, "tex_wall_tile", "tex_wall_tile", "stairs", 4, -4),
        (118, 140, 1, 4, "tex_wall_tile", "tex_wall_tile", "normal", -4, -4),
        (140, 160, 0, 5, "tex_wall_stairs", "tex_wall_stairs", "stairs", -4, 4),
        (160, 164, 0, 10, "tex_wall_tile", "tex_wall_tile", "normal", 4, 4),
        (164, 196, 5, 10, "tex_wall_tile", "tex_wall_ad", "normal", 4, 4),
    ],
    "ramps": [
        ("esc_up", 52, 62, 4, 5, config.ESC_PUSH),
        ("esc_up", 140, 160, 4, 5, config.ESC_PUSH),
    ],
    "blocks": [
        (52, 62, 3, 4, "tex_wall_escalator"),
        (140, 160, 3, 4, "tex_wall_escalator"),
    ],
    # x=96에 닿으면 청소 중인 문(98, 5)이 드러나고 옆 셔터(x=98, y 1~3)가 열린다
    "fake_goal": {
        "x": 96,
        "door": (98, 5),
        "shutter": {"x": 98, "y0": 1, "y1": 4},
        "sign": "청소 중",
    },
    "pillars": [(42, 2), (42, 5), (176, 7)],
    "wall_signs": [
        (20, "left"),
        (46, "right"),
        (90, "left"),
        (130, "left"),
        (184, "right"),
    ],
    "goal_door": (196, 7),
    "gates": [{"x": 29, "lanes": 4, "open_lanes": [3], "height": 0.5}],
    "obstacles": [
        ("tourist", 12, 3),
        ("flyer", 20, 4),
        ("staff", 31, 7.4, {"watch_yaw": math.pi, "away_yaw": 0.0}),
        ("boss", 47, 6.5),
        ("coworker", 84, 2),
        ("friend", 90, 5.5),
        ("phone_walker", 121, 2.5),
        ("cart_granny", 132, 2.5),
        ("crowd", 150, (0, 3), 3),
        ("esc_stander", 148, 4.5),
        ("boss", 167, 8.5),
        ("flyer", 178, 7),
        ("help_seeker", 186, 9.3),
        ("crowd", 191, None, 3),
    ],
    # 행인 (이름, x, y): 같은 방향(+x)으로 걸어가는 배경 사람이다 (설명은 스테이지 2의 표 위).
    # 스테이지 2보다 많이 둔다. 걷는 줄(x ~ x + 14)이 개찰구(x=29)·셔터(x=98)·기둥 칸에 걸리지
    # 않게 놓았다(계단을 오르는 한 명만 예외). 폭 3m 통로(x 118~140)에는 방해꾼과 길을 막지
    # 않게 한 명만 둔다
    "pedestrians": [
        # 승강장: 개찰구(x=29) 앞에서 끝나게 둔다
        ("commuter1", 8.0, 0.7),
        ("commuter3", 10.0, 5.5),
        ("commuter2", 11.0, 1.9),
        # 대합실: 기둥 칸(x=42, y 2·5)이 남긴 틈(y 1 이하, 3.4~4.6, 6.4 이상)으로 지나가는 줄만 쓴다
        ("commuter4", 31.5, 3.5),
        ("commuter5", 32.5, 7.5),  # 첫째 상사(47, 6.5)와 1m 넘게 떨어져 선다
        ("commuter1", 34.5, 1.0),  # 껌(44, 1) 위를 지나간다
        ("commuter3", 36.0, 4.6),
        # 올라가는 계단: 에스컬레이터 옆 보통 계단(y 3 미만)을 걸어 오른다. 줄이 계단에 걸려
        # 판마다 새 자리를 뽑지 못하므로 늘 이 자리에서 시작한다
        ("commuter2", 48.0, 2.4),
        # 계단 위 넓은 통로: 셔터(x=98) 앞에서 끝나게 둔다
        ("commuter2", 62.5, 4.9),  # 심호흡(72, 5)은 머리 위에 떠 있어 그 밑을 지나간다
        ("commuter5", 63.0, 1.6),
        ("commuter4", 64.0, 6.3),
        ("commuter1", 65.0, 3.3),
        ("commuter3", 74.0, 5.0),
        ("commuter2", 80.0, 6.5),
        ("commuter4", 81.0, 3.5),
        # 아래층 통로(폭 3m): 휴대전화(y=2.5)·수레(y=2.5) 줄을 비켜, 빠른 사람 한 명만
        ("commuter2", 119.0, 3.5),
        # 마지막 통로: 둘째 상사(x=167)·전단지(x=178)·기둥(176, 7)을 비켜 간다
        ("commuter1", 163.5, 5.6),
        ("commuter3", 168.5, 8.9),
    ],
    "items": [
        ("breath", 16, 4.5, "high"),
        ("gum", 44, 1, "floor"),
        ("breath", 72, 5, "high"),
        ("shortcut", 123, None, "floor"),
        ("breath", 162, 1.5, "high"),
        ("gum", 182, 6, "floor"),
    ],
}

# ---------------------------------------------------------------- 스테이지 4: 환승 지옥
STAGE4: dict[str, Any] = {
    "name": "환승 지옥",
    "length": 180,
    "goal_x": 177,
    "player_start": (2.5, 3.0, 0.0),
    "base_rate": 1.9,
    "segments": [
        (0, 22, 0, 6, "tex_wall_tile", "tex_psd_panel", "normal", 0, 0),
        (22, 34, 0, 6, "tex_wall_stairs", "tex_wall_stairs", "stairs", 0, 4),
        (34, 80, 0, 12, "tex_wall_tile", "tex_wall_ad", "normal", 4, 4),
        (80, 86, 2, 10, "tex_wall_tile", "tex_wall_tile", "normal", 4, 4),
        (86, 120, 2, 8, "tex_wall_ad", "tex_wall_tile", "normal", 4, 4),
        (120, 130, 3, 7, "tex_wall_stairs", "tex_wall_stairs", "stairs", 4, 0),
        (130, 156, 0, 5, "tex_wall_tile", "tex_wall_ad", "normal", 0, 0),
        (156, 160, 0, 10, "tex_wall_tile", "tex_wall_tile", "normal", 0, 0),
        (160, 178, 6, 10, "tex_wall_tile", "tex_wall_ad", "normal", 0, 0),
    ],
    "ramps": [("esc_up", 22, 34, 5, 6, config.ESC_PUSH)],
    "blocks": [
        (22, 34, 4, 5, "tex_wall_escalator"),
        (42, 74, 4, 8, "tex_wall_ad"),  # 갈림길 가운데 벽
    ],
    "floor_zones": [("moving", 88, 118, 2, 4, config.MOVING_PUSH)],
    # 바로 앞(x=137) 왼벽의 WC 표지 때문에 진짜 길처럼 보이는 막다른 골목 (의도한 함정)
    "dead_ends": [
        {"x0": 140, "x1": 146, "side": "left", "depth": 3, "sign": TEX_WALL_SIGN_WC},
    ],
    "pillars": [(100, 6), (112, 6)],
    "wall_signs": [
        (16, "left"),
        (60, "left"),
        (104, "right"),
        (137, "left"),
        (150, "right"),
    ],
    "goal_door": (178, 8),
    "gates": [{"x": 83, "lanes": 4, "open_lanes": [0], "height": 0.5}],
    "obstacles": [
        ("tourist", 10, 3),
        ("flyer", 18, 2),
        ("crowd", 28, (0, 4), 3),
        ("esc_stander", 25, 5.5),
        ("esc_stander", 31, 5.5),
        ("crowd", 56, (0, 4), 2),
        ("cart_granny", 66, 2),
        ("coworker", 52, 10),
        ("boss", 66, 10),
        ("staff", 85, 9.4, {"watch_yaw": math.pi, "away_yaw": 0.0}),
        ("phone_walker", 100, 3),
        ("flyer", 110, 6),
        ("friend", 133, 2.5),
        ("help_seeker", 150, 3.8),
        ("boss", 162, 8.5),
        ("crowd", 170, None, 3),
    ],
    # 행인 (이름, x, y): 같은 방향(+x)으로 걸어가는 배경 사람이다 (설명은 스테이지 2의 표 위).
    # 스테이지 3보다 많이 둔다. 걷는 줄(x ~ x + 14)이 개찰구(x=83)·벽·기둥 칸·계단에 걸리지
    # 않게 놓았다. 가운데 벽(x 42~74)이 가른 길과 이동 보도(y 2~4) 옆 통로에는 비어 있는
    # 줄만 쓰고, 막다른 골목(x 140~146)에는 세우지 않는다
    "pedestrians": [
        # 승강장: 계단(x=22) 앞에서 끝나게 둔다. 관광객(10, 3)·전단지(18, 2)를 비켜 위·아래로 걷는다
        ("commuter1", 7.0, 0.8),
        ("commuter3", 7.5, 5.0),
        # 갈림길 앞쪽 아래 길(y 0~4): 인파(x=56) 앞에서 끝나게 둔다
        ("commuter2", 36.5, 0.7),
        ("commuter4", 38.5, 2.0),
        ("commuter1", 40.5, 3.3),
        # 갈림길 앞쪽 위 길(y 8~12): 동료(52, 10)와 1m 이상 떨어져 걷는다
        ("commuter5", 37.0, 8.7),
        ("commuter3", 39.0, 11.3),
        ("commuter4", 44.0, 9.0),  # 같은 길을 앞서 걷는 줄: 뒤(37, 8.7)가 더 느려 겹치지 않는다
        # 인파 뒤 아래 길: 껌(62, 2)·수레 할머니(66, 2)와 1m 넘게 떨어진 줄. 개찰구 앞에서 끝난다
        ("commuter3", 58.5, 0.7),
        ("commuter1", 60.5, 3.3),
        # 인파 뒤 위 길: 상사(66, 10)·심호흡(60, 10.5)과 1m 넘게 떨어진 줄. 개찰구 앞에서 끝난다
        ("commuter2", 58.0, 8.7),
        ("commuter5", 62.0, 11.4),
        # 환승 통로: 이동 보도(y 2~4)와 기둥 칸(y 6~7)을 비킨 y 5.0·7.5 줄이다. 개찰구(x=83)
        # 뒤에서 시작해 계단(x=120) 앞에서 끝난다
        ("commuter4", 86.0, 5.0),
        ("commuter2", 91.0, 7.5),
        ("commuter3", 102.0, 5.0),  # 전단지(110, 6)와 1m 떨어져 지나간다
        ("commuter1", 106.0, 7.5),
        # 아래층 통로(폭 5m): 친구(133, 2.5)·도움 요청하는 사람(150, 3.8)을 비켜 세 줄로 걷는다
        ("commuter5", 134.0, 0.8),
        ("commuter4", 134.5, 4.4),  # 막다른 골목(y 5 이상) 앞은 y 4.4까지만 쓴다
        ("commuter2", 140.0, 2.0),
    ],
    "items": [
        ("breath", 60, 10.5, "high"),
        ("gum", 62, 2, "floor"),
        ("breath", 104, 6.5, "high"),
        ("shortcut", 122, None, "floor"),
    ],
}

# ---------------------------------------------------------------- 스테이지 5: 금요일 막차
STAGE5: dict[str, Any] = {
    "name": "금요일 막차",
    "length": 202,
    "goal_x": 199,
    "player_start": (2.5, 2.5, 0.0),
    "base_rate": 2.0,
    "segments": [
        (0, 18, 0, 5, "tex_wall_tile", "tex_psd_panel", "normal", -4, -4),
        (18, 28, 0, 7, "tex_wall_stairs", "tex_wall_stairs", "stairs", -4, 0),
        (28, 34, 0, 8, "tex_wall_tile", "tex_wall_tile", "normal", 0, 0),
        (
            34,
            76,
            0,
            10,
            "tex_wall_construction",
            "tex_wall_construction",
            "normal",
            0,
            0,
        ),
        (76, 80, 0, 10, "tex_wall_tile", "tex_wall_tile", "normal", 0, 0),
        (80, 104, 6, 10, "tex_wall_tile", "tex_wall_ad", "normal", 0, 0),
        (104, 110, 4, 10, "tex_wall_tile", "tex_wall_tile", "normal", 0, 0),
        (110, 120, 4, 8, "tex_wall_stairs", "tex_wall_stairs", "stairs", 0, -4),
        (120, 140, 3, 7, "tex_wall_tile", "tex_wall_tile", "normal", -4, -4),
        (140, 160, 3, 8, "tex_wall_stairs", "tex_wall_stairs", "stairs", -4, 4),
        (160, 164, 0, 8, "tex_wall_tile", "tex_wall_tile", "normal", 4, 4),
        (164, 200, 0, 4, "tex_wall_tile", "tex_wall_ad", "normal", 4, 4),
    ],
    "ramps": [
        ("esc_stop", 18, 28, 4, 5, 0.0),  # 점검 중: 계단처럼 걸어 오른다
        ("esc_down", 18, 28, 6, 7, -config.ESC_PUSH),  # 거꾸로 오르는 지름길
        ("esc_up", 140, 160, 7, 8, config.ESC_PUSH),
    ],
    "blocks": [
        (18, 28, 3, 4, "tex_wall_escalator"),
        (18, 28, 5, 6, "tex_wall_escalator"),
        (40, 44, 0, 7, "tex_wall_construction"),
        (50, 54, 3, 10, "tex_wall_construction"),
        (60, 64, 0, 7, "tex_wall_construction"),
        (68, 72, 3, 10, "tex_wall_construction"),
        (140, 160, 6, 7, "tex_wall_escalator"),
    ],
    "pillars": [(130, 5)],
    "wall_signs": [(12, "left"), (90, "left"), (130, "right"), (180, "left")],
    "goal_door": (200, 2),
    "gates": [
        {"x": 31, "lanes": 4, "open_lanes": [0], "height": 0.5},
        {"x": 107, "lanes": 4, "open_lanes": [3], "height": 0.5},
    ],
    "obstacles": [
        ("tourist", 8, 2.5),
        ("flyer", 14, 3),
        ("crowd", 23, (0, 3), 3),
        ("staff", 33, 7.4, {"watch_yaw": math.pi, "away_yaw": 0.0}),
        ("phone_walker", 47, 8.5),
        ("coworker", 57, 5),
        ("friend", 66, 8.5),
        ("boss", 74, 5),
        ("staff", 109, 4.6, {"watch_yaw": math.pi, "away_yaw": 0.0}),
        ("phone_walker", 122, 5),
        ("cart_granny", 132, 5),
        ("help_seeker", 137, 6.4),
        ("crowd", 150, (3, 6), 3),
        ("esc_stander", 146, 7.5),
        ("esc_stander", 154, 7.5),
        ("boss", 167, 2),
        ("flyer", 178, 2),
        ("crowd", 188, None, 3),
        ("friend", 195, 2),
    ],
    # 행인 (이름, x, y): 같은 방향(+x)으로 걸어가는 배경 사람이다 (설명은 스테이지 2의 표 위).
    # 스테이지 4보다 많이 둔다. 걷는 줄(x ~ x + 14)이 개찰구(x=31·107)와 기둥 칸(130, 5)에
    # 걸리지 않게 놓았다(계단을 내려가는 한 명만 예외). 공사 구간 벽 사이의 3m 통로에는 줄을
    # 둘까지만 쓴다. 같은 줄에 선 두 사람은 뒤쪽이 더 느리다 (무작위 배치는 이름을 섞는다)
    "pedestrians": [
        # 공사 구간 입구: 개찰구(x=31) 뒤에서 시작해 첫 벽(x 40~44)의 위 통로(y 7~10)로 간다
        ("commuter1", 34.5, 9.5),
        ("commuter3", 35.0, 7.5),
        # 둘째 벽(x 50~54)의 아래 통로(y 0~3): 껌(52, 1.5)과 1m 안팎으로 떨어진 두 줄(y 0.5·2.6).
        # y 0.5 줄의 앞사람(48)은 뒤(44.5)보다 빠르고, 벽(x=60)에 막혀 그 앞에서 선다
        ("commuter4", 44.5, 0.5),
        ("commuter1", 45.5, 2.6),
        ("commuter2", 48.0, 0.5),
        # 셋째 벽(x 60~64)의 위 통로(y 7~10): 두 줄이 넷째 벽(x=68)에 막혀 그 앞에서 선다
        ("commuter3", 54.4, 9.5),
        ("commuter5", 54.6, 7.5),
        # 넷째 벽(x 68~72)의 아래 통로(y 0~3): 두 줄
        ("commuter1", 64.8, 0.7),
        ("commuter4", 65.5, 2.5),
        # 넷째 벽 뒤에서 좁은 복도(x 80~104, y 6~10)까지: 세 줄(y 6.5·8.0·9.4)에 두 명씩.
        # 상사(74, 5)와 3m, 심호흡(92, 8)과 1.2m 넘게 떨어져 걷는다
        ("commuter5", 73.0, 9.4),
        ("commuter4", 74.0, 8.0),
        ("commuter3", 76.8, 8.0),
        ("commuter4", 77.5, 6.5),
        ("commuter2", 79.0, 9.4),
        ("commuter3", 90.0, 6.5),
        # 계단(x 110~120)을 내려가는 한 줄: 개찰구(x=107) 뒤에서 시작해 아래층 통로(x 123)에서 끝난다
        ("commuter5", 109.0, 6.3),
        # 아래층 통로(y 3~7): 기둥(130, 5)을 위·아래로 비킨 두 줄. 도움 요청하는 사람(137, 6.4) 앞에서 끝난다
        ("commuter2", 121.0, 3.5),
        ("commuter1", 121.5, 6.5),
        # 끝 구간(y 0~4): 상사(167, 2)·전단지(178, 2)를 1m 안팎으로 비켜 걷고 인파(x=188) 앞에서 끝난다.
        # y 0.7 줄의 앞사람(170)은 뒤(162)보다 빠르다
        ("commuter2", 160.5, 3.0),
        ("commuter5", 162.0, 0.7),
        ("commuter1", 170.0, 0.7),
    ],
    "items": [
        ("breath", 10, 4, "high"),
        ("gum", 52, 1.5, "floor"),
        ("breath", 92, 8, "high"),
        ("shortcut", 124, None, "floor"),
        ("breath", 176, 3, "high"),
    ],
}

STAGES: dict[int, dict[str, Any]] = {
    1: STAGE1,
    2: STAGE2,
    3: STAGE3,
    4: STAGE4,
    5: STAGE5,
}


def get_stage_data(number: int) -> dict[str, Any]:
    """number번 스테이지의 원본 데이터. 아직 없는 스테이지면 KeyError."""
    try:
        return STAGES[number]
    except KeyError:
        raise KeyError(f"스테이지 {number} 데이터는 아직 없습니다.") from None


def next_stage_number(number: int) -> int:
    """number번 다음 스테이지의 번호. 마지막 스테이지 다음은 첫 스테이지다."""
    numbers = sorted(STAGES)
    return numbers[(numbers.index(number) + 1) % len(numbers)]
