# 첫 화면 '게임 설명' Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement
> this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 첫 화면에서 '게임 설명'을 골라 조작키·게이지 규칙, 아이템, 방해꾼 설명을 읽게 한다.

**Architecture:** 글과 그림 이름은 `help_data.py`(데이터), 쪽 넘기기와 그리기는
`help_mode.py`(게임 모드), 첫 화면은 `title_mode.py`의 두 항목 메뉴로 나눈다.

**Tech Stack:** Python 3.11.9, pico2d, Galmuri11

**Spec:** `docs/superpowers/specs/2026-12-01-title-help-screen-design.md`

## Global Constraints
- `bladder_run_resource\resource\`는 읽기 전용. 그림은 manifest에 있는 것만 쓴다.
- 1280×720, Galmuri11(11의 배수 크기), 외부 라이브러리 없음.
- 설명의 수치는 `config.py` 값으로 만든다.
- 사용자 규칙이 스킬보다 우선: 테스트·시뮬레이션·리뷰(에이전트 포함) 없음, 실행·FPS 확인은
  사용자, 커밋은 시킬 때만. 그래서 TDD·커밋 단계는 넣지 않는다. 확인은 lint뿐이다.
- PEP 8·black·isort 형식, 모든 함수에 타입 표기, 한국어 docstring·주석, 한 줄 88칸 이하.

## Review Focus
1. 글자가 칸·화면 밖으로 넘침 → 22pt 한 줄을 한글 17자 안팎(칸 글 폭 약 440px)으로 쓴다.
   실제 모양은 사용자가 확인한다.
2. 설명의 수치가 게임과 다름 → 수치는 모두 `config`에서 f-string으로 만든다 (Task 1).
3. 첫 화면에서 SPACE를 바로 누름 → `init()`이 `시작`을 골라 지금처럼 스테이지 선택 (Task 3).
4. 양끝에서 ←→를 더 누름, 설명을 나갔다 다시 들어옴 → 쪽을 `clamp`하고 `init()`에서
   1쪽으로 (Task 2).
5. 스테이지 3 가짜 골인이 드러남 → 청소부·셔터를 글에 넣지 않는다 (Task 1).

---

### Task 1: 설명 데이터

**Files:** Create `help_data.py`

**Interfaces:**
- Consumes: `config`의 수치.
- Produces:
  - `@dataclass(frozen=True) class Entry`: `sprite: str | None`, `name: str`,
    `lines: tuple[str, ...]`, `tip: str = ""`
  - `GOAL_TEXT: str`, `KEY_ROWS: tuple[tuple[str, str], ...]`,
    `GAUGE_RULES: tuple[str, ...]`, `ITEMS: tuple[Entry, ...]`, `ITEM_NOTE: str`,
    `OBSTACLE_PAGES: tuple[tuple[Entry, ...], ...]`

- [ ] 조작키 6줄(마우스, W·S, A·D, SHIFT, SPACE, ESC)과 게이지 규칙 6줄
- [ ] 아이템: `item_breath` 심호흡, `item_gum` 껌, `item_shortcut` 지름길
- [ ] 방해꾼 1쪽: tourist, flyer, boss, friend, staff, coworker (`npc_<이름>_front`)
- [ ] 방해꾼 2쪽: 인파(`npc_commuter1_front`), 휴대전화(`commuter4`), 어르신(`commuter5`),
      에스컬레이터(`commuter2`), 도움(`beggar`), 남는 칸은 그림 없는 '공통 규칙'

### Task 2: 설명 화면

**Files:** Create `help_mode.py`; Modify `config.py` (`GUIDE_*` 배치·색. `HELP_*`는 도움을
청하는 사람의 수치라 쓰지 않는다)

**Interfaces:**
- Consumes: Task 1의 이름들, `title_mode`(호출 시점에만).
- Produces: 게임 모드 `help_mode` (`init/finish/pause/resume/handle_event(s)/update/draw`),
  `turn(step: int) -> None`

- [ ] ←→ 쪽 넘기기(양끝에서 멈춤), ESC → `title_mode`, 창 닫기 → 종료
- [ ] 위에 "게임 설명 · 쪽 제목", 아래에 "쪽/전체 ←→ 넘기기 · ESC 첫 화면"
- [ ] 1쪽 두 단(조작키 / 게이지), 2쪽 카드 3장(그림 2배), 3쪽부터 가로 2 × 세로 3 칸

### Task 3: 첫 화면 메뉴

**Files:** Modify `title_mode.py`, `config.py` (`TITLE_BLINK_PERIOD` 주석)

**Interfaces:**
- Consumes: `help_mode`, `stage_select_mode`.
- Produces: `move(step: int) -> None`, `choose() -> None`; `blink_visible`은 그대로 둔다.

- [ ] `시작` / `게임 설명`, ↑↓ 고르기, SPACE 결정, ESC·창 닫기 종료
- [ ] 고른 항목은 강조색 굵은 글씨, 앞의 "▶"가 깜박임. 아래에 조작 안내 한 줄

### Task 4: lint

- [ ] `python -m py_compile` (`*.py`, `tools/*.py`) — Expected: 오류 없음
- [ ] 읽기 전용 AST 검사 — Expected: 기존 3건(sound.py, text.py)만
