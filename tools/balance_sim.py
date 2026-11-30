"""밸런스 계산: 게임을 실행하지 않고 stage_data로 스테이지마다 최종 게이지를 구한다.

실행 (프로젝트 폴더에서): ``python tools/balance_sim.py``

사양 9-5의 세 가지 플레이를 계산해 목표와 견주고, ±5%p를 넘으면 경고한다.

- 걷기만: 늘 걷는다.
- 걷기 + 아이템: 지나는 길의 아이템을 모두 먹는다.
- 권장 플레이: 게이지가 80% 미만이고 오르는 계단이 아니면 달린다. 아이템도 모두 먹는다.

게이지 50% 이상의 감속과 계단 규칙은 셋 모두에 적용한다. 통로를 +x로 곧장 간다고 보며
가속·감속, 방해꾼 충돌, NPC 이동, 에스컬레이터·무빙워크, 가짜 골인의 정지는 넣지 않는다.
목표가 100%를 넘는 경우가 있어 게이지는 가득 찬 뒤에도 계속 쌓는다.
"""

import logging
import sys
from dataclasses import dataclass, replace
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # 게임 모듈 위치

import config  # noqa: E402
import stage_data  # noqa: E402
from stage import ItemSpec, Stage, build_stage  # noqa: E402

SIM_STEP = 0.01  # 계산 간격(초)
TOLERANCE = 5.0  # 목표와의 차이가 이 값(%p)을 넘으면 경고한다
SWEAT_GAUGE = config.STAGE_THRESHOLDS[0]  # 이 게이지(%)부터 느려진다
NO_RUN_GAUGE = config.STAGE_THRESHOLDS[1]  # 이 게이지(%)부터 달리지 않는다
HEADER = "   게이지   목표      차이     시간  경우"  # 한글은 두 칸 폭

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Strategy:
    """계산할 플레이 방식."""

    name: str
    takes_items: bool
    runs: bool


STRATEGIES = (
    Strategy("걷기만", takes_items=False, runs=False),
    Strategy("걷기 + 아이템", takes_items=True, runs=False),
    Strategy("권장 플레이", takes_items=True, runs=True),
)
# 스테이지별 목표 최종 게이지(%). 순서는 STRATEGIES와 같다 (사양 9-5)
TARGETS = {
    1: (29, 10, 7),
    2: (71, 37, 26),
    3: (103, 47, 39),
    4: (112, 64, 45),
    5: (143, 91, 84),
}


@dataclass(frozen=True)
class Runner:
    """계산 중인 플레이어의 상태. 속도는 늘 그 순간의 최고 속도다."""

    x: float
    gauge: float = 0.0  # %
    freeze: float = 0.0  # 껌이 게이지를 붙잡는 남은 시간(초)
    seconds: float = 0.0  # 걸린 시간(초)


def advance(stage: Stage, runner: Runner, can_run: bool) -> Runner:
    """SIM_STEP초만큼 나아가고 게이지를 올린 새 상태."""
    slope = stage.segment_at(runner.x).uphill  # +x로 갈 때 1 오르막, -1 내리막
    running = can_run and slope <= 0 and runner.gauge < NO_RUN_GAUGE
    speed = config.RUN_MAX if running else config.WALK_MAX
    multiplier = config.RUN_GAUGE_MULT if running else 1.0
    if runner.gauge >= SWEAT_GAUGE:
        speed *= config.SWEAT_SPEED_MULT
    if slope > 0:
        speed *= config.STAIR_UP_SPEED
        multiplier *= config.STAIR_UP_GAUGE
    elif slope < 0:
        speed *= config.STAIR_DOWN_SPEED
    frozen = min(runner.freeze, SIM_STEP)
    rise = stage.base_rate * multiplier * (SIM_STEP - frozen)
    return Runner(
        x=runner.x + speed * SIM_STEP,
        gauge=runner.gauge + rise,
        freeze=runner.freeze - frozen,
        seconds=runner.seconds + SIM_STEP,
    )


def take_item(runner: Runner, item: ItemSpec) -> Runner:
    """item을 먹은 새 상태. 모르는 종류면 ValueError."""
    if item.kind == stage_data.BREATH:
        gauge = max(0.0, runner.gauge - config.ITEM_BREATH_GAUGE_DROP)
        return replace(runner, gauge=gauge)
    if item.kind == stage_data.GUM:
        freeze = max(runner.freeze, config.ITEM_GUM_FREEZE_TIME)
        return replace(runner, freeze=freeze)
    if item.kind == stage_data.SHORTCUT:
        # 사양대로 늘 같은 거리다. 옆 통로가 있는 스테이지는 게임 속 도착점이 조금 다르다
        return replace(runner, x=item.x + config.SHORTCUT_FORWARD_DIST)
    raise ValueError(f"모르는 아이템 종류입니다: {item.kind}")


def collect(
    runner: Runner, ahead: tuple[ItemSpec, ...]
) -> tuple[Runner, tuple[ItemSpec, ...]]:
    """지나온 아이템을 x 순서로 먹고 (새 상태, 남은 아이템)을 돌려준다.

    지름길로 건너뛴 구간의 아이템은 지나는 길에 없으므로 버린다.
    """
    while ahead and ahead[0].x <= runner.x:
        item, ahead = ahead[0], ahead[1:]
        runner = take_item(runner, item)
        if item.kind == stage_data.SHORTCUT:
            ahead = tuple(other for other in ahead if other.x > runner.x)
    return runner, ahead


def simulate(stage: Stage, strategy: Strategy) -> Runner:
    """strategy대로 시작 위치에서 goal_x까지 간 마지막 상태."""
    items = stage.items if strategy.takes_items else ()
    ahead = tuple(sorted(items, key=lambda item: item.x))
    runner = Runner(x=stage.player_start[0])
    while runner.x < stage.goal_x:
        runner, ahead = collect(advance(stage, runner, strategy.runs), ahead)
    return runner


def report(stage: Stage) -> None:
    """한 스테이지의 표를 출력하고, 목표에서 벗어난 줄에는 경고를 붙인다."""
    name = stage_data.get_stage_data(stage.number)["name"]
    logger.info("")
    logger.info("Stage %d %s (상승률 %.1f%%/초)", stage.number, name, stage.base_rate)
    logger.info(HEADER)
    for strategy, target in zip(STRATEGIES, TARGETS[stage.number], strict=True):
        runner = simulate(stage, strategy)
        gap = runner.gauge - target
        logger.info(
            "  %6.1f%% %5.0f%% %+7.1f%%p %6.1f초  %s",
            runner.gauge,
            target,
            gap,
            runner.seconds,
            strategy.name,
        )
        if abs(gap) > TOLERANCE:
            logger.warning(
                "  경고: Stage %d %s: 목표와 %+.1f%%p 차이 (허용 ±%.0f%%p)",
                stage.number,
                strategy.name,
                gap,
                TOLERANCE,
            )


def main() -> None:
    """모든 스테이지의 표를 출력한다. 스테이지 데이터가 잘못됐으면 예외가 그대로 난다."""
    logging.basicConfig(level=logging.INFO, format="%(message)s", stream=sys.stdout)
    for number in sorted(stage_data.STAGES):
        report(build_stage(number))


if __name__ == "__main__":
    main()
