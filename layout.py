"""판마다 행인과 아이템의 자리를 새로 뽑는다 (방해꾼·지형·기둥·개찰구는 그대로).

build_stage는 늘 같은 스테이지를 만든다 (밸런스 시뮬레이션과 테스트가 기대는 것). 판을 시작할 때
play_mode.init이 randomize_layout을 한 번 거쳐, 행인·아이템 자리만 바꾼 새 Stage를 쓴다.
다시 하기도 init을 거치므로 판마다 다른 배치가 나온다. 일시정지에서 돌아올 때는 init을 거치지
않으니 배치가 그대로다.

- config.RANDOM_LAYOUT을 끄면 배치표(stage_data.py) 그대로다.
- config.RANDOM_LAYOUT_SEED에 정수를 주면 (값 + 스테이지 번호)로 뽑아 늘 같은 배치가 나온다.
- 난수는 여기서 만든 random.Random으로만 뽑아, 전역 random의 상태는 건드리지 않는다.
"""

import dataclasses
import logging
import random
from collections.abc import Sequence

import config
from layout_items import place_items
from layout_walkers import place_walkers
from stage import ItemSpec, PedestrianSpec, Stage

_log = logging.getLogger(__name__)


def make_rng(number: int) -> random.Random:
    """한 판에 쓸 난수기. 씨앗이 없으면 판마다 다르고, 있으면 (씨앗 + 스테이지 번호)로 고정된다."""
    seed = config.RANDOM_LAYOUT_SEED
    return random.Random(None if seed is None else seed + number)


def randomize_layout(stage: Stage, rng: random.Random | None = None) -> Stage:
    """행인과 아이템 자리를 새로 뽑은 스테이지. 그 밖의 것은 stage 그대로다.

    config.RANDOM_LAYOUT이 꺼져 있으면 stage를 그대로 돌려 준다.
    """
    if not config.RANDOM_LAYOUT:
        return stage
    if rng is None:
        rng = make_rng(stage.number)
    with_items = dataclasses.replace(stage, items=place_items(stage, rng))
    walkers = place_walkers(with_items, rng)
    result = dataclasses.replace(with_items, pedestrians=walkers)
    _log.info(
        "스테이지 %d 배치: 아이템 %d/%d개, 행인 %d/%d명이 새 자리",
        stage.number,
        _moved_items(stage.items, result.items),
        len(result.items),
        _moved_walkers(stage.pedestrians, result.pedestrians),
        len(result.pedestrians),
    )
    return result


def _moved_items(before: Sequence[ItemSpec], after: Sequence[ItemSpec]) -> int:
    """자리가 바뀐 아이템 수."""
    return sum(old != new for old, new in zip(before, after, strict=True))


def _moved_walkers(
    before: Sequence[PedestrianSpec], after: Sequence[PedestrianSpec]
) -> int:
    """자리가 바뀐 행인 수. 이름은 섞이므로 자리만 견준다."""
    pairs = zip(before, after, strict=True)
    return sum((old.x, old.y) != (new.x, new.y) for old, new in pairs)
