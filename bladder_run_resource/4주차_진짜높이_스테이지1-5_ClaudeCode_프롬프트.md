# BLADDER RUN — 4주차: 진짜 높이(계단·에스컬레이터) + Stage 1·3·4·5

3주차 1인칭(레이캐스팅) 빌드와 "새 방해꾼 추가" 빌드 위에 이어서 작업한다. 기존 구조와 규칙은 그대로 따른다.
- 모든 수치는 config.py에 둔다. 단위는 m · s · rad를 쓰고, 시점 px만 예외다.
- 객체는 `get_billboard()`와 원기둥 `get_bb()`를 쓴다.
- 기존 장애물·아이템의 동작과 수치는 이 문서에서 바꾸라고 한 것만 바꾼다.

이번 작업은 두 부분이다. **Part A(Stage 2 고치기)를 끝내고 커밋한 뒤에 Part B를 시작한다.**
- **Part A**: 엔진에 진짜 높이를 넣고, 지금 구현된 Stage 2의 계단을 실제로 4 m 올라가는 계단으로 바꾼다.
- **Part B**: 계단 옆 에스컬레이터 같은 나머지 요소를 만들고, Stage 1·3·4·5와 스테이지 선택 화면을 구현한다.

맵 그림(평면도·단면도)은 아티팩트 "BLADDER RUN 스테이지 맵"에 있다. 난이도 목표는 프로젝트 문서 `claude/스테이지_난이도_설계.md`에 있다.

---

## 0. 바뀌는 것 한 줄 요약
바닥에 높이가 생긴다. 계단을 오르면 눈높이가 실제로 올라가고, 계단 아래에서는 위층 사람이 머리부터 보인다. 계단 위에서는 내리막 끝이 가려진다. 계단 옆에는 에스컬레이터가 있어서 "계단으로 갈까, 에스컬레이터를 탈까"를 고르게 된다.

## 1. 범위
**만들 것**
- Part A
  - 칸마다 바닥 높이(`floor_h`)
  - 높이를 반영한 벽 그리기, 계단 앞면(챌판) 그리기, 꼭대기 가림
  - 발 높이 기준 점프·착지, 눈높이 따라가기
  - 계단 오르기·내려가기 규칙, 두 칸씩 오르기, 굴러떨어짐
  - Stage 2에 높이 적용
- Part B
  - 에스컬레이터(올라감/내려옴/점검 중), 무빙워크, 통로 안 벽(`blocks`), 막다른 길, 개찰구 여러 개
  - 에스컬레이터에 선 사람(`esc_stander`)
  - Stage 3의 가짜 골인(청소 중) 이벤트와 청소부 NPC
  - Stage 1·3·4·5 데이터
  - 스테이지 선택 화면, 다음 스테이지로 넘어가기, 클리어·최고 기록 저장
  - 밸런스 계산 스크립트 `tools/balance_sim.py`

**유지할 것**
- 게이지 규칙, 기존 장애물·새 방해꾼 동작, 아이템 3종, 사운드, HUD 그림, 인트로(처음 한 번)

**만들지 말 것**
- 설정 화면(감도, 흔들림 끄기 메뉴)
- 랭킹, 발표 영상
- 바닥 캐스팅(픽셀 단위 바닥 텍스처)

## 2. 새 리소스 (사용자가 넣어 둠)
`resource/` 안의 파일은 기존 규칙대로 수정·생성하지 않는다. manifest에 키가 없으면 아래 임시 표시로 대신하고, 어떤 키가 없었는지 콘솔에 한 번만 출력하고 보고서에도 적는다.

| 키 | 크기 / 프레임 | 쓰는 곳 | 없을 때 |
|---|---|---|---|
| `tex_stair_riser` | 96×24, 1f | 계단 앞면. 위쪽 노란 띠가 디딤판 모서리 | 단색 (154,160,171), 위 1/4은 노랑 |
| `tex_esc_step` | 96×24, 4f (가로 한 줄) | 에스컬레이터 디딤판 앞면. 올라가는 쪽은 f0→f3, 내려오는 쪽은 f3→f0, `ESC_ANIM_FPS` | 단색 (74,80,92) |
| `tex_wall_escalator` | 96×288, 1f | 계단과 에스컬레이터 사이 칸막이 | 단색 (124,196,218) |
| `tex_wall_construction` | 96×288, 1f | Stage 5 공사 가림막 | 노랑 (255,210,63) |
| `tex_shutter` | 96×288, 1f | Stage 3 셔터 | 회색 (154,163,173) |
| `tex_door_wc_cleaning` | 96×288, 1f | Stage 3 가짜 골인 문 | 주황 (255,138,61) |
| `prop_esc_closed` | 144×144, 1f | 점검 중 에스컬레이터 입구 바리케이드 (충돌 없음, 장식) | 생략 |
| `prop_cleaning_sign` | 144×144, 1f | Stage 3 가짜 WC 앞 입간판 (장식) | 생략 |
| `npc_cleaner_front` | 144×144, 2f | Stage 3 청소부. f0 평소, f1 손 들어 막기 | `npc_staff_front` |

- 텍스처를 그릴 때는 `tex.w`, `tex.h`를 읽어서 쓴다. 크기가 달라져도 동작해야 한다.
- 에스컬레이터에 선 사람은 새 그림 없이 `npc_commuter1~5_front` 중 하나를 쓴다.

## 3. 데이터 형식 확장 (stage_data.py)
기존 형식은 그대로 읽히게 한다(하위 호환).

**구간**: `(x0, x1, y0, y1, 왼벽, 오른벽, 바닥, h0, h1)`
- `h0`, `h1`은 그 구간의 x0, x1에서의 바닥 높이(m)다. 7개짜리 옛 형식이면 h0 = h1 = 0이다.
- 바닥 `'normal'`이면 h0 = h1이다. `'stairs'`이면 h0 → h1로 칸마다 계단식으로 바뀐다(4절).

**새 키** (없으면 빈 것으로 본다)

| 키 | 형식 | 뜻 |
|---|---|---|
| `ramps` | `(종류, x0, x1, y0, y1, push)` | 계단 구간 안의 에스컬레이터 줄. 종류는 `'esc_up'`, `'esc_down'`, `'esc_stop'`이다. 높이는 같은 x의 계단과 같다. push는 +x 방향 m/s(내려오는 쪽은 음수, 점검 중은 0) |
| `blocks` | `(x0, x1, y0, y1, 텍스처)` | 통로 안의 직사각형 벽. 칸막이, 갈림길 가운데 벽, 공사 가림막 |
| `floor_zones` | `('moving', x0, x1, y0, y1, push)` | 평지 무빙워크 |
| `dead_ends` | `{'x0','x1','side','depth','sign'}` | 통로 옆으로 파인 막다른 골목. 안쪽 끝 벽 칸 하나를 `sign` 텍스처로 |
| `fake_goal` | `{'x','door','shutter':{'x','y0','y1'},'sign'}` | Stage 3 가짜 골인 (9-3절) |
| `gates` | dict 하나 또는 **리스트** | 리스트면 개찰구 여러 개. dict면 `[dict]`로 바꿔서 쓴다 |

- **인파**: `('crowd', x, y, n)`에서 y가 `(y0, y1)` 튜플이면 그 폭만 막는다. `None`이면 지금처럼 통로 전체 폭이다.
- **새 장애물** `('esc_stander', x, y)`: 7-2절.
- **골인 벽**: Stage 2의 `goal_wall`이 없는 스테이지는 자동으로 만든다. 끝벽에서 `goal_door` 칸은 `tex_door_wc`, 나머지 칸은 `tex_wc_tile`이다. 마지막 3 m의 옆벽도 `tex_wc_tile`로 바꾼다.

## 4. 높이 엔진 (map_grid.py)
- 칸마다 `floor_h[x][y]`를 둔다. 벽 칸은 None이다.
- **계단 칸 높이**: 구간의 x 방향 칸 i(0부터)에 대해 `h = h0 + (h1 − h0) * (i + 0.5) / (x1 − x0)`이다.
  - 한 칸 = 1 m이므로 계단은 1 m마다 한 단씩 오른다(Stage 2는 0.2 m씩, 나머지는 0.4 m씩).
  - 같은 x의 에스컬레이터 칸도 높이가 같다.
- **칸 사이 이동**: 높이 차가 `STEP_MAX`(0.45 m) 이하면 지나갈 수 있다. 그보다 크면 벽처럼 막는다.
  - 계단과 에스컬레이터는 칸막이로 나뉘어 있으니, 이 규칙은 데이터 실수를 막는 안전장치 역할이다.
- `floor_at(x, y)`: 위치의 바닥 높이를 돌려준다.
- `stair_dir_at(x, y)`: 계단 칸이면 오르막 방향 단위벡터(+x 또는 −x), 아니면 None을 돌려준다.
- `push_at(x, y)`: 에스컬레이터·무빙워크 칸이면 미는 속도 벡터를, 아니면 0을 돌려준다.
- 미니맵(M)은 바닥 높이를 밝기로 그린다(낮을수록 어둡게). 계단은 줄무늬, 에스컬레이터는 화살표로 표시한다.

## 5. 렌더링 (raycaster.py)
**눈높이**
- `eye_z = foot_z + EYE_HEIGHT + bob_y`다. foot_z는 6절의 절대 발 높이다.
- 땅에 서 있을 때 `foot_z`는 `floor_h`를 `EYE_FOLLOW_TIME`(0.15초)에 걸쳐 부드럽게 따라간다. 그래서 계단 한 단마다 덜컥거리지 않는다.

**벽**
- 광선이 벽에 닿기 직전에 있던 열린 칸의 높이를 `base_h`로 쓴다.
  - 아래 y = `horizon_y + (base_h − eye_z) * proj / d`
  - 위 y = 아래 y + `wall_top_h * proj / d`
- `wall_top_h`는 그 칸이 속한 구간의 `max(h0, h1) − base_h + WALL_HEIGHT`다.
  - 계단통 벽은 위층 천장까지 높게 그려진다.
  - 벽이 WALL_HEIGHT보다 높으면 텍스처를 늘리지 말고 **세로로 반복**한다(clip_draw를 두 번 이상).
- 빌보드의 z는 그 위치의 `floor_at()`을 더해서 쓴다. 'high' 아이템은 floor_h + 기존 높이다.

**계단 앞면과 꼭대기 가림** (이번 작업의 핵심)
- DDA로 칸 경계를 넘을 때마다 양쪽 칸의 높이 `h_a`(가까운 쪽), `h_b`(먼 쪽)를 비교한다. 거리는 그 경계까지의 수직 거리 t다.
  - **h_b > h_a (오르막 앞면)**:
    - 앞면을 그린다. 화면 y 범위는 `horizon_y + (h_a − eye_z)·proj/t`부터 `horizon_y + (h_b − eye_z)·proj/t`까지다.
    - 텍스처는 `tex_stair_riser`, 에스컬레이터 칸이면 `tex_esc_step`의 현재 프레임이다.
    - 앞면 높이에 맞게 늘려도 된다.
  - **h_b < h_a (내리막 모서리)**: 앞면은 그리지 않는다.
- 열마다 **가림선 `occl_y`**를 둔다. 처음 값은 화면 맨 아래다.
  - 경계를 하나 처리할 때마다 `occl_y = max(occl_y, horizon_y + (max(h_a, h_b) − eye_z)·proj/t)`로 올린다. pico2d는 y가 위로 증가한다.
  - 앞면은 occl_y보다 아래 부분을 그리지 않는다.
  - 벽도 아래 y를 `max(아래 y, 그 거리까지의 occl_y)`로 잘라서 그린다.
- 열마다 `(t, occl_y)` 목록을 저장한다. 빌보드 세로줄을 그릴 때 그 빌보드보다 가까운 마지막 occl_y를 찾고, **그 아래 부분은 잘라서** 그린다(src 영역을 줄여서 clip_draw).
  - 그 결과 계단 아래에서는 위층 NPC의 머리부터 보이고, 계단 위에서는 내리막 끝에 있는 NPC가 가려진다.
- 앞면 사이의 디딤판 면은 따로 그리지 않는다. 바닥 그라데이션이 보이면 된다.
  - 단, 플레이어가 계단 칸에 있으면 기존처럼 바닥색을 `FLOOR_COLOR_STAIRS`로 바꾼다.

**성능 예산** (3주차 기준 평균 55fps를 지킨다)
- 앞면 계산과 그리기는 `RISER_MAX_DIST`(16 m) 안에서만 한다.
- 앞면은 `RISER_STRIP_W`(8 px) 폭으로 그린다. 광선 두 개 중 하나의 결과를 쓴다. 가림선은 모든 열에서 계산한다.
- 화면 높이가 2 px 미만인 앞면은 그리지 않는다. 가림선 갱신은 한다.
- 가까운 `RISER_NEAR_COUNT`(8)개까지만 텍스처로 그린다. 그보다 먼 계단은 열마다 사각형 하나로 칠한다(`FLOOR_COLOR_STAIRS`, 가림선부터 마지막 계단 위 모서리까지).
- F7로 평균 FPS를 본다. 계단을 정면으로 보며 오를 때 50fps 아래로 떨어지면 다음을 차례로 시도하고 보고한다.
  1. `RISER_NEAR_COUNT`를 4로 낮추기
  2. `RISER_STRIP_W`를 16으로 늘리기
  3. `STAIR_RISERS_TEXTURED = False`(앞면을 단색 사각형으로)

## 6. 플레이어 물리 (player.py)
**발 높이와 점프**
- 높이를 절대값 `foot_z`로 관리한다. 기존 `player.z`(점프 높이)는 `foot_z − floor_at(x, y)`로 계산해서 쓴다.
  - 개찰구 넘기와 'high' 아이템 판정은 이 상대 높이로 그대로 한다.
- 공중: `foot_z`에 중력을 적용한다. `foot_z ≤ floor_at()`이 되는 순간 착지한다.
  - 오르막에서 점프하면 바닥이 올라와 있어서 더 빨리 착지한다.
- 땅: 다른 칸으로 걸어서 내려갈 때 높이 차가 `STEP_MAX` 이하면 떨어지지 않고 따라 내려간다(계단).

**계단** (`stair_dir_at()`이 None이 아닌 칸, `'esc_stop'` 포함)
- 이동 방향과 오르막 방향의 내적이 0보다 크면 **오르는 중**이다.
  - 최대 속도 × `STAIR_UP_SPEED`(0.7)
  - 게이지 상승 × `STAIR_UP_GAUGE`(1.3). 껌 효과 중이면 0
  - 기존 "계단 구역 ×0.7" 배율은 이것으로 바꾼다. 두 번 곱하지 않는다.
- 내적이 0보다 작으면 **내려가는 중**이다.
  - 최대 속도 × `STAIR_DOWN_SPEED`(1.15)
  - `DECEL_GROUND` × `STAIR_DOWN_DECEL`(0.5). 잘 안 멈춘다
- **두 칸씩 오르기**: 오르는 중에 착지한 뒤 `STAIR_HOP_WINDOW`(0.25초) 안에 다시 점프하면, 다음 착지까지 0.7 감속을 적용하지 않는다(×1.0). 게이지 ×1.3은 그대로다.
- **굴러떨어짐**: 오르는 중에 넘어지면(기존 넘어짐 조건: 속력 ≥ 4.5 m/s로 충돌) 기존 넘어짐 효과에 더해 아래 처리를 한다.
  - 0.5초 동안 오르막 반대 방향으로 `STAIR_FALL_BACK`(3 m) 밀려난다. 벽 충돌은 그대로 적용한다.
  - 화면 흔들림을 0.3초 준다.
  - 말풍선 "으악!"을 띄운다.

**에스컬레이터·무빙워크** (`push_at()`이 0이 아닌 칸)
- 땅에 있으면 매 프레임 `위치 += push · dt`다. push는 속도 v에 더하지 않는다. 그래서 손을 떼면 v는 0이 되고, 에스컬레이터만 움직인다.
- 넘어짐 판정용 속력은 `|v + push|`다.
  - 에스컬레이터에서 걸으면 3.3 + 2.0 = 5.3이라 부딪히면 넘어진다.
  - 무빙워크에서 걸으면 3.3 + 1.5 = 4.8이라 역시 넘어진다.
- 계단 감속·게이지 배율은 **적용하지 않는다**(`esc_stop` 제외).
- **안내 방송**: 칸에 들어설 때 `|v| > 1.0`이면 말풍선을 띄우고 sfx_warning을 낸다. 같은 줄에서는 한 번만 띄우고, 벌칙은 없다.
  - 에스컬레이터: "에스컬레이터에서 걷거나 뛰지 마세요"
  - 무빙워크: "무빙워크에서는 걷지 마세요"
- 내려오는 에스컬레이터를 거꾸로 오르면 실제 속도는 v − 2.0이다. 걸으면 1.3 m/s, 달리면 4.7 m/s다.

## 7. 새 NPC
### 7-1. 청소부 `Cleaner` (`npc_cleaner_front`)
Stage 3 이벤트에서만 나온다(9-3절). 충돌 원기둥은 기본값이고, 부딪혀도 정지 없이 막기만 한다.

### 7-2. 에스컬레이터에 선 사람 `EscStander` (`npc_commuter1~5_front` 중 하나)
- 자기 칸의 push로 움직인다. 줄 끝(x1)에 닿으면 줄 시작(x0)으로 돌아간다.
- 플레이어가 줄 시작 2 m 안에 있으면 돌아가지 않고 기다린다. 눈앞에서 사람이 나타나지 않게 하기 위해서다.
- 충돌하면 정지 없이 단단한 벽처럼 막는다. 폭 1 m 줄이라 앞지를 수 없다.
  - 그래서 뒤에 붙으면 2.0 m/s에 갇힌다. 넘어짐 조건(속력 ≥ 4.5)은 그대로 적용한다.
- 기본 숨쉬기 애니메이션(f0/f1, 1.2초)을 쓴다.

## 8. Part A — Stage 2 고치기
기존 STAGE2를 **통째로 바꾸지 말고** 아래만 고친다. `goal_wall`, `deco`, 새 방해꾼 배치 등 나머지 키는 그대로 둔다.

```python
'segments': [   # x0, x1, y0, y1, 왼벽, 오른벽, 바닥, h0, h1
    (0,   40,  0, 6, 'tex_wall_tile',   'tex_wall_train', 'normal', 0, 0),
    (40,  46,  0, 8, 'tex_wall_tile',   'tex_wall_tile',  'normal', 0, 0),
    (46,  70,  0, 8, 'tex_wall_ad',     'tex_wall_tile',  'normal', 0, 0),
    (70,  90,  1, 6, 'tex_wall_stairs', 'tex_wall_stairs','stairs', 0, 4),   # 20 m 동안 4 m 오름
    (90, 148,  0, 7, 'tex_wall_tile',   'tex_wall_ad',    'normal', 4, 4),   # 윗층 통로
],
'gates': [{'x': 42.5, 'lanes': 4, 'open_lanes': [3], 'height': 0.5}],      # 리스트로
```
- 계단 위 인파(x 78)와 윗층 오브젝트는 자동으로 높이를 따라간다(5절 빌보드 z). 좌표는 그대로다.
- **확인할 것**
  - 계단 아래(x ≈ 68)에서 위를 보면 앞면이 층층이 보인다. 윗층 통로 벽은 화면 위쪽에 보인다.
  - 윗층 x 98의 관광객은 계단을 오르는 동안 머리부터 보인다.
  - 윗층에서 돌아서 계단 아래를 보면 계단 끝이 가려진다.
  - 계단에서 달리다 인파에 부딪히면 굴러떨어진다.
  - 걷기만 할 때 게이지: 약 71%(±3%p). 계단 감속과 ×1.3이 반영된 값이다. 기존 62%는 계단 감속을 빼고 계산한 값이었다.
  - 평균 FPS 55 이상(계단을 보며 오를 때 50 이상).

## 9. Part B — 나머지 요소와 Stage 1·3·4·5

### 9-1. 스테이지 데이터
아래를 stage_data.py에 그대로 추가한다. 좌표가 벽·기둥과 겹치면 가장 가까운 빈 칸으로 옮기고 보고한다.

```python
STAGE1 = {   # 한산한 아침 역
  'length': 92,
  'goal_x': 89,
  'player_start': (2.5, 3.5, 0),
  'base_rate': 1.0,
  'segments': [
    (0, 24, 0, 7, 'tex_wall_tile', 'tex_wall_train', 'normal', 0, 0),
    (24, 30, 0, 8, 'tex_wall_tile', 'tex_wall_tile', 'normal', 0, 0),
    (30, 50, 0, 9, 'tex_wall_ad', 'tex_wall_tile', 'normal', 0, 0),
    (50, 60, 5, 9, 'tex_wall_stairs', 'tex_wall_stairs', 'stairs', 0, 4),
    (60, 90, 2, 8, 'tex_wall_tile', 'tex_wall_ad', 'normal', 4, 4),
  ],
  'ramps': [
    ('esc_up', 50, 60, 8, 9, 2),
  ],
  'blocks': [
    (50, 60, 7, 8, 'tex_wall_escalator'),
  ],
  'pillars': [
    (40, 3),
    (40, 6),
  ],
  'wall_signs': [
    (18, 'left'),
    (44, 'right'),
    (75, 'left'),
  ],
  'goal_door': (90, 5),
  'gates': [
    {'x': 27, 'lanes': 4, 'open_lanes': [1, 2], 'height': 0.5},
  ],
  'obstacles': [
    ('tourist', 12, 3.5),
    ('flyer', 36, 6),
    ('friend', 46, 2),
    ('tourist', 64, 5),
  ],
  'items': [
    ('breath', 16, 5.5, 'high'),
    ('breath', 78, 6.5, 'high'),
  ]
}
```

```python
STAGE3 = {   # 청소 중입니다!
  'length': 198,
  'goal_x': 195,
  'player_start': (2.5, 3, 0),
  'base_rate': 1.5,
  'segments': [
    (0, 26, 0, 6, 'tex_wall_tile', 'tex_wall_train', 'normal', 0, 0),
    (26, 32, 0, 8, 'tex_wall_tile', 'tex_wall_tile', 'normal', 0, 0),
    (32, 52, 0, 8, 'tex_wall_ad', 'tex_wall_tile', 'normal', 0, 0),
    (52, 62, 0, 5, 'tex_wall_stairs', 'tex_wall_stairs', 'stairs', 0, 4),
    (62, 98, 1, 7, 'tex_wall_tile', 'tex_wall_ad', 'normal', 4, 4),
    (98, 118, 1, 4, 'tex_wall_tile', 'tex_wall_tile', 'stairs', 4, -4),
    (118, 140, 1, 4, 'tex_wall_tile', 'tex_wall_tile', 'normal', -4, -4),
    (140, 160, 0, 5, 'tex_wall_stairs', 'tex_wall_stairs', 'stairs', -4, 4),
    (160, 164, 0, 10, 'tex_wall_tile', 'tex_wall_tile', 'normal', 4, 4),
    (164, 196, 5, 10, 'tex_wall_tile', 'tex_wall_ad', 'normal', 4, 4),
  ],
  'ramps': [
    ('esc_up', 52, 62, 4, 5, 2),
    ('esc_up', 140, 160, 4, 5, 2),
  ],
  'blocks': [
    (52, 62, 3, 4, 'tex_wall_escalator'),
    (140, 160, 3, 4, 'tex_wall_escalator'),
  ],
  'fake_goal': {'x': 96, 'door': (98, 5), 'shutter': {'x': 98, 'y0': 1, 'y1': 4}, 'sign': '청소 중'},
  'pillars': [
    (42, 2),
    (42, 5),
    (176, 7),
  ],
  'wall_signs': [
    (20, 'left'),
    (46, 'right'),
    (90, 'left'),
    (130, 'left'),
    (184, 'right'),
  ],
  'goal_door': (196, 7),
  'gates': [
    {'x': 29, 'lanes': 4, 'open_lanes': [3], 'height': 0.5},
  ],
  'obstacles': [
    ('tourist', 12, 3),
    ('flyer', 20, 4),
    ('staff', 31, 7.4, {'watch_yaw': math.pi, 'away_yaw': 0}),
    ('boss', 47, 6.5),
    ('coworker', 84, 2),
    ('friend', 90, 5.5),
    ('phone_walker', 121, 2.5),
    ('cart_granny', 132, 2.5),
    ('crowd', 150, (0, 3), 3),
    ('esc_stander', 148, 4.5),
    ('boss', 167, 8.5),
    ('flyer', 178, 7),
    ('help_seeker', 186, 9.3),
    ('crowd', 191, None, 3),
  ],
  'items': [
    ('breath', 16, 4.5, 'high'),
    ('gum', 44, 1, 'floor'),
    ('breath', 72, 5, 'high'),
    ('shortcut', 123, None, 'floor'),
    ('breath', 162, 1.5, 'high'),
    ('gum', 182, 6, 'floor'),
  ]
}
```

```python
STAGE4 = {   # 환승 지옥
  'length': 180,
  'goal_x': 177,
  'player_start': (2.5, 3, 0),
  'base_rate': 1.9,
  'segments': [
    (0, 22, 0, 6, 'tex_wall_tile', 'tex_wall_train', 'normal', 0, 0),
    (22, 34, 0, 6, 'tex_wall_stairs', 'tex_wall_stairs', 'stairs', 0, 4),
    (34, 80, 0, 12, 'tex_wall_tile', 'tex_wall_ad', 'normal', 4, 4),
    (80, 86, 2, 10, 'tex_wall_tile', 'tex_wall_tile', 'normal', 4, 4),
    (86, 120, 2, 8, 'tex_wall_ad', 'tex_wall_tile', 'normal', 4, 4),
    (120, 130, 3, 7, 'tex_wall_stairs', 'tex_wall_stairs', 'stairs', 4, 0),
    (130, 156, 0, 5, 'tex_wall_tile', 'tex_wall_ad', 'normal', 0, 0),
    (156, 160, 0, 10, 'tex_wall_tile', 'tex_wall_tile', 'normal', 0, 0),
    (160, 178, 6, 10, 'tex_wall_tile', 'tex_wall_ad', 'normal', 0, 0),
  ],
  'ramps': [
    ('esc_up', 22, 34, 5, 6, 2),
  ],
  'blocks': [
    (22, 34, 4, 5, 'tex_wall_escalator'),
    (42, 74, 4, 8, 'tex_wall_ad'),
  ],
  'floor_zones': [
    ('moving', 88, 118, 2, 4, 1.5),
  ],
  'dead_ends': [
    {'x0': 140, 'x1': 146, 'side': 'left', 'depth': 3, 'sign': 'tex_wall_sign_wc'},
  ],
  'pillars': [
    (100, 6),
    (112, 6),
  ],
  'wall_signs': [
    (16, 'left'),
    (60, 'left'),
    (104, 'right'),
    (137, 'left'),
    (150, 'right'),
  ],
  'goal_door': (178, 8),
  'gates': [
    {'x': 83, 'lanes': 4, 'open_lanes': [0], 'height': 0.5},
  ],
  'obstacles': [
    ('tourist', 10, 3),
    ('flyer', 18, 2),
    ('crowd', 28, (0, 4), 3),
    ('esc_stander', 25, 5.5),
    ('esc_stander', 31, 5.5),
    ('crowd', 56, (0, 4), 2),
    ('cart_granny', 66, 2),
    ('coworker', 52, 10),
    ('boss', 66, 10),
    ('staff', 85, 9.4, {'watch_yaw': math.pi, 'away_yaw': 0}),
    ('phone_walker', 100, 3),
    ('flyer', 110, 6),
    ('friend', 133, 2.5),
    ('help_seeker', 150, 3.8),
    ('boss', 162, 8.5),
    ('crowd', 170, None, 3),
  ],
  'items': [
    ('breath', 60, 10.5, 'high'),
    ('gum', 62, 2, 'floor'),
    ('breath', 104, 6.5, 'high'),
    ('shortcut', 122, None, 'floor'),
  ]
}
```

```python
STAGE5 = {   # 금요일 막차
  'length': 202,
  'goal_x': 199,
  'player_start': (2.5, 2.5, 0),
  'base_rate': 2.0,
  'segments': [
    (0, 18, 0, 5, 'tex_wall_tile', 'tex_wall_train', 'normal', -4, -4),
    (18, 28, 0, 7, 'tex_wall_stairs', 'tex_wall_stairs', 'stairs', -4, 0),
    (28, 34, 0, 8, 'tex_wall_tile', 'tex_wall_tile', 'normal', 0, 0),
    (34, 76, 0, 10, 'tex_wall_construction', 'tex_wall_construction', 'normal', 0, 0),
    (76, 80, 0, 10, 'tex_wall_tile', 'tex_wall_tile', 'normal', 0, 0),
    (80, 104, 6, 10, 'tex_wall_tile', 'tex_wall_ad', 'normal', 0, 0),
    (104, 110, 4, 10, 'tex_wall_tile', 'tex_wall_tile', 'normal', 0, 0),
    (110, 120, 4, 8, 'tex_wall_stairs', 'tex_wall_stairs', 'stairs', 0, -4),
    (120, 140, 3, 7, 'tex_wall_tile', 'tex_wall_tile', 'normal', -4, -4),
    (140, 160, 3, 8, 'tex_wall_stairs', 'tex_wall_stairs', 'stairs', -4, 4),
    (160, 164, 0, 8, 'tex_wall_tile', 'tex_wall_tile', 'normal', 4, 4),
    (164, 200, 0, 4, 'tex_wall_tile', 'tex_wall_ad', 'normal', 4, 4),
  ],
  'ramps': [
    ('esc_stop', 18, 28, 4, 5, 0),
    ('esc_down', 18, 28, 6, 7, -2),
    ('esc_up', 140, 160, 7, 8, 2),
  ],
  'blocks': [
    (18, 28, 3, 4, 'tex_wall_escalator'),
    (18, 28, 5, 6, 'tex_wall_escalator'),
    (40, 44, 0, 7, 'tex_wall_construction'),
    (50, 54, 3, 10, 'tex_wall_construction'),
    (60, 64, 0, 7, 'tex_wall_construction'),
    (68, 72, 3, 10, 'tex_wall_construction'),
    (140, 160, 6, 7, 'tex_wall_escalator'),
  ],
  'pillars': [
    (130, 5),
  ],
  'wall_signs': [
    (12, 'left'),
    (90, 'left'),
    (130, 'right'),
    (180, 'left'),
  ],
  'goal_door': (200, 2),
  'gates': [
    {'x': 31, 'lanes': 4, 'open_lanes': [0], 'height': 0.5},
    {'x': 107, 'lanes': 4, 'open_lanes': [3], 'height': 0.5},
  ],
  'obstacles': [
    ('tourist', 8, 2.5),
    ('flyer', 14, 3),
    ('crowd', 23, (0, 3), 3),
    ('staff', 33, 7.4, {'watch_yaw': math.pi, 'away_yaw': 0}),
    ('phone_walker', 47, 8.5),
    ('coworker', 57, 5),
    ('friend', 66, 8.5),
    ('boss', 74, 5),
    ('staff', 109, 4.6, {'watch_yaw': math.pi, 'away_yaw': 0}),
    ('phone_walker', 122, 5),
    ('cart_granny', 132, 5),
    ('help_seeker', 137, 6.4),
    ('crowd', 150, (3, 6), 3),
    ('esc_stander', 146, 7.5),
    ('esc_stander', 154, 7.5),
    ('boss', 167, 2),
    ('flyer', 178, 2),
    ('crowd', 188, None, 3),
    ('friend', 195, 2),
  ],
  'items': [
    ('breath', 10, 4, 'high'),
    ('gum', 52, 1.5, 'floor'),
    ('breath', 92, 8, 'high'),
    ('shortcut', 124, None, 'floor'),
    ('breath', 176, 3, 'high'),
  ]
}
```

### 9-2. 스테이지별 구현 메모
- **공통**: `blocks`의 텍스처는 칸 네 면 모두에 쓴다. `'tex_wall_escalator'` 칸막이도 일반 벽처럼 시야를 막는다.
- **Stage 1**: 계단 옆 에스컬레이터는 비어 있다. 첫 계단에서 높이와 꼭대기 가림을 보여주는 것이 목적이다.
- **Stage 4**
  - 막다른 골목(x 140~146)의 안쪽 벽은 `tex_wall_sign_wc`다. 바로 앞 왼벽(x 137)에도 WC 표지가 있어서 진짜 길처럼 보인다(의도한 함정).
- **Stage 5**
  - 점검 중 에스컬레이터(x 18~28, y 4~5) 입구(x 18.3)에 `prop_esc_closed`를 장식으로 세운다. 충돌은 없고, 통과할 수 있다.
  - 내려오는 에스컬레이터(y 6~7)는 거꾸로 오르는 지름길이다. 7-2절의 선 사람은 없다.

### 9-3. Stage 3 가짜 골인 이벤트
- 처음에는 HUD 목표를 `fake_goal.x`(96)로 쓴다. 문 칸 `(98, 5)`는 `tex_door_wc_cleaning`이고, 끝벽의 나머지 칸은 `tex_wc_tile`이다. 셔터 칸 `x=98, y 1~3`은 `tex_shutter` 벽이다.
- 문 앞 1.5 m에 `prop_cleaning_sign`을 세운다.
- 플레이어 x ≥ 96이 되면 한 번만 실행한다.
  1. 플레이어 1.5초 정지(Stunned와 같은 처리, 게이지는 계속 오른다)
  2. 문 앞에 청소부 등장(f1), 말풍선 "지금 청소 중이에요~ 반대편 화장실 쓰세요!", sfx_warning
  3. 0.5초 뒤 화면 흔들림 0.6초, 셔터 칸을 열린 칸으로 바꾼다. 셔터 앞에 fx_dust를 띄운다.
  4. HUD 목표를 `goal_x`(195)로 바꾸고, "WC까지" 숫자가 0.5초 동안 노랗게 깜빡인다.
- 셔터 뒤는 바로 내리막 계단이다(내리막 감속 0.5). 내리막 끝의 폰 보는 직장인은 꼭대기에서 가려져 안 보여야 한다(5절 가림).

### 9-4. 스테이지 선택과 진행
- **StageSelectMode**: TitleMode에서 SPACE를 누르면 연다.
  - 카드 5장을 가로로 놓는다. 카드에는 번호, 이름, 상승률, 최고 기록(시간·게이지)을 보여준다.
  - 클리어하지 못한 스테이지의 다음 스테이지는 잠긴다. Stage 1은 항상 열려 있다.
  - ←→로 고르고, SPACE로 시작하고, ESC로 타이틀에 간다.
- 인트로는 지금처럼 처음 한 번만 Stage 1 앞에 재생한다.
- **ResultMode CLEAR**: "SPACE 다음 스테이지 / R 다시하기 / ESC 선택 화면"을 보여준다. Stage 5를 클리어하면 "SPACE 엔딩"이다. 엔딩은 노란 화면에 "모든 화장실 정복" 한 줄이면 된다.
- **저장**: `save.json`(실행 폴더, resource/ 밖)에 저장한다. 내용은 `{'cleared': [1,2], 'best': {'1': [time, gauge], ...}}`다.
  - 파일이 없거나 깨졌으면 새로 만든다.
- **HUD**: 오른쪽 위 `STAGE n`에 현재 번호를 쓴다.

### 9-5. 밸런스 계산 스크립트 `tools/balance_sim.py`
게임을 실행하지 않고 stage_data.py를 읽어서 스테이지마다 아래 표를 출력한다.

| 경우 | 규칙 |
|---|---|
| 걷기만 | 3.3 m/s. 게이지 50% 이상이면 ×0.9. 계단은 6절 규칙 |
| 걷기 + 아이템 | 지나가는 길의 아이템을 모두 먹는다. 심호흡 −15%(0 미만 없음), 껌 3초 정지, 지름길 +13.3 m |
| 권장 플레이 | 게이지 80% 미만이고, 오르는 계단이 아니면 달린다(6.7 m/s, 게이지 ×`RUN_GAUGE_MULT`). 아이템을 모두 먹는다 |

- 방해꾼 충돌, NPC 이동, 에스컬레이터는 계산하지 않는다.
- 결과를 아래 목표와 비교해서 ±5%p를 넘으면 경고를 출력한다.

| 스테이지 | 걷기만 | 걷기 + 아이템 | 권장 플레이 |
|---|---|---|---|
| 1 | 29% | 10% | 7% |
| 2 | 71% | 37% | 26% |
| 3 | 103% | 47% | 39% |
| 4 | 112% | 64% | 45% |
| 5 | 143% | 91% | 84% |

- **`RUN_GAUGE_MULT`**: 기획서 규칙은 "달리면 게이지 ×1.6"이다.
  - 3주차 코드에 이 규칙이 있는지 먼저 확인한다.
  - 없으면 config에 `RUN_GAUGE_MULT = 1.6`으로 추가하고 게이지 상승에 적용한 뒤 보고한다.
  - 이미 다른 값이면 바꾸지 말고 그 값으로 계산해서 보고한다.

## 10. config.py에 추가할 상수
```python
# 높이
STEP_MAX = 0.45; EYE_FOLLOW_TIME = 0.15
# 계단
STAIR_UP_SPEED = 0.7; STAIR_UP_GAUGE = 1.3
STAIR_DOWN_SPEED = 1.15; STAIR_DOWN_DECEL = 0.5
STAIR_HOP_WINDOW = 0.25; STAIR_FALL_BACK = 3.0; STAIR_FALL_BACK_TIME = 0.5
# 에스컬레이터·무빙워크
ESC_PUSH = 2.0; MOVING_PUSH = 1.5; ESC_ANIM_FPS = 8; ESC_ANNOUNCE_SPEED = 1.0
ESC_STANDER_WAIT_DIST = 2.0
# 렌더링
RISER_MAX_DIST = 16.0; RISER_STRIP_W = 8; RISER_NEAR_COUNT = 8; RISER_MIN_PX = 2
STAIR_RISERS_TEXTURED = True
# 달리기 게이지 (9-5 참고)
RUN_GAUGE_MULT = 1.6
# Stage 3 이벤트
FAKE_GOAL_STUN = 1.5; SHUTTER_DELAY = 0.5; SHUTTER_SHAKE = 0.6
```
- 기존 계단 배율 상수(×0.7)는 `STAIR_UP_SPEED`로 합친다. 같은 의미의 상수가 두 개 남으면 안 된다.

## 11. 디버그
- **F9**: 다음 스테이지로 바로 이동한다(1→2→…→5→1). 콘솔에만 출력한다.
- **F10**: 높이 디버그. 미니맵 칸에 floor_h 숫자를 쓰고, 화면 가림선(occl_y)을 열마다 점으로 찍는다. B 키처럼 녹화용 화면에는 기본으로 꺼져 있다.
- 기존 F1~F8, B, G, M은 그대로다.

## 12. 작업 순서 (단계마다 실행해서 확인하고 커밋)
**Part A**
1. **데이터와 물리**: 구간 h0/h1 읽기(옛 형식 호환), floor_h·STEP_MAX, foot_z 점프·착지, 눈높이 따라가기, 계단 오르기·내려가기·두 칸씩·굴러떨어짐. 렌더링은 아직 벽 높이만 반영한다.
   → `커밋: 바닥 높이와 계단 물리`
2. **렌더링**: base_h 벽, 벽 세로 반복, 앞면, 가림선, 빌보드 높이·잘라 그리기, 성능 예산, F10.
   → `커밋: 계단 앞면과 꼭대기 가림 렌더링`
3. **Stage 2 적용**: 8절 변경, 확인 항목 전부, FPS 측정.
   → `커밋: Stage 2 진짜 높이 적용`

**Part B**
4. **요소**: ramps(3종), 칸막이, 무빙워크, blocks, dead_ends, gates 리스트, 인파 y 범위, 안내 방송, EscStander, 골인 벽 자동 생성.
   → `커밋: 에스컬레이터·무빙워크·새 지형 요소`
5. **스테이지**: Stage 1 → 3(가짜 골인 이벤트·청소부) → 4 → 5 순서로 넣고, 하나씩 처음부터 끝까지 플레이해 본다.
   → `커밋: Stage 1·3·4·5`
6. **진행과 밸런스**: StageSelectMode, 다음 스테이지·엔딩, save.json, F9, balance_sim.py와 목표 비교.
   → `커밋: 스테이지 선택·저장·밸런스 점검`

각 단계가 끝나면 무엇을 바꿨는지, 어떻게 확인했는지, 계단을 보며 오를 때와 평지의 평균 FPS를 짧게 보고한다. 6단계에서는 balance_sim.py 출력 표를 그대로 붙인다.

## 13. 완료 기준
- [ ] Stage 2에서 계단을 오르면 눈높이가 4 m 올라가고, 계단 아래에서 위층 NPC가 머리부터 보인다.
- [ ] 윗층에서 내리막을 보면 아래쪽 끝이 가려진다(Stage 3 셔터 뒤 내리막).
- [ ] 계단 오르막은 느리고 게이지가 더 오르며, 두 칸씩 오르기로 감속을 없앨 수 있다. 오르막에서 넘어지면 굴러떨어진다.
- [ ] 에스컬레이터에 가만히 서 있으면 올라가고, 걸으면 빨라지지만 부딪히면 넘어진다. 선 사람 뒤에서는 갇힌다.
- [ ] 내려오는 에스컬레이터를 걸어서는 거의 못 오르고, 달리면 오를 수 있다.
- [ ] Stage 3에서 가짜 골인 → 청소부 → 셔터 열림 → 목표 변경이 한 번만, 순서대로 일어난다.
- [ ] Stage 1→5를 스테이지 선택 화면에서 고르고, 클리어하면 다음 스테이지가 열린다. 껐다 켜도 기록이 남는다.
- [ ] balance_sim.py 결과가 9-5절 목표와 ±5%p 안이다.
- [ ] 평지 평균 55fps 이상, 계단을 보며 오를 때 50fps 이상이다.
- [ ] 새 리소스가 하나도 없어도 임시 표시로 Stage 1~5를 끝까지 플레이할 수 있다.
- [ ] 새 수치는 모두 config.py에 있다.

## 14. 하지 말 것
- `resource/` 안의 파일 수정·생성 금지(manifest.json 포함). save.json은 resource/ 밖에 둔다.
- 외부 라이브러리 추가 금지(pico2d + 표준 라이브러리 + pico2d가 이미 쓰는 sdl2만).
- 바닥 캐스팅 금지.
- Part A를 커밋하기 전에 Part B 시작 금지.
- 9절 데이터의 배치·수치를 임의로 바꾸지 않는다. 겹침 때문에 옮긴 것은 보고한다. 밸런스가 목표와 다르면 고치지 말고 보고한다(조정은 사용자가 결정).
