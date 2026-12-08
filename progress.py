"""진행 상황: 깬 스테이지와 스테이지별 최고 기록을 실행 폴더의 save.json에 남긴다.

내용은 {"cleared": [1, 2], "best": {"1": [걸린 시간(초), 게이지(%)], ...}}이다.
파일이 없거나 내용이 깨졌으면 빈 기록으로 새로 만든다. 있는데 열 수 없으면 덮어쓰지 않는다.
읽고 쓰기에 실패해도 게임은 이어진다 (로그를 남긴다).
최고 기록은 가장 짧은 시간이고, 시간이 같으면 게이지가 낮은 쪽이다.
Stage 1은 늘 열려 있고, 다른 스테이지는 바로 앞 스테이지를 깨야 열린다.
"""

import json
import logging
import math
import os
import sys
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path

import stage_data

if getattr(sys, "frozen", False):   # exe로 실행 중이면
    SAVE_PATH = Path(sys.executable).resolve().parent / "save.json"
else:                                # python main.py로 실행 중이면
    SAVE_PATH = Path(__file__).resolve().parent / "save.json"
FIRST_STAGE = 1

_log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Record:
    """한 스테이지의 기록: 걸린 시간(초)과 끝났을 때의 게이지(%)."""

    seconds: float
    gauge: float


@dataclass(frozen=True)
class Progress:
    """저장하는 내용: 깬 스테이지 번호들과 스테이지별 최고 기록."""

    cleared: frozenset[int] = frozenset()
    best: Mapping[int, Record] = field(default_factory=dict)

    def is_unlocked(self, number: int) -> bool:
        return number == FIRST_STAGE or number - 1 in self.cleared

    def with_clear(self, number: int, record: Record) -> "Progress":
        """number번 스테이지를 record로 깬 새 기록. 최고 기록은 더 나을 때만 바뀐다."""
        best = dict(self.best)
        old = best.get(number)
        if old is None or (record.seconds, record.gauge) < (old.seconds, old.gauge):
            best[number] = record
        return Progress(self.cleared | {number}, best)


# ---------------------------------------------------------------- JSON
def _stage_number(raw: object) -> int:
    if type(raw) is not int or raw not in stage_data.STAGES:  # bool도 거른다
        raise ValueError(f"없는 스테이지 번호: {raw!r}")
    return raw


def _amount(raw: object) -> float:
    """기록의 시간·게이지 값: 0 이상의 유한한 수."""
    if type(raw) not in (int, float) or not 0 <= raw < math.inf:
        raise ValueError(f"잘못된 기록 값: {raw!r}")
    return float(raw)


def from_json(data: object) -> Progress:
    """저장 파일의 JSON 내용을 기록으로 바꾼다. 모양이나 값이 다르면 ValueError."""
    if not isinstance(data, dict):
        raise ValueError("저장 내용이 객체가 아닙니다.")
    cleared, best = data.get("cleared"), data.get("best")
    if not isinstance(cleared, list) or not isinstance(best, dict):
        raise ValueError("cleared 목록이나 best 객체가 없습니다.")
    records: dict[int, Record] = {}
    for key, pair in best.items():
        if not isinstance(pair, list) or len(pair) != 2:
            raise ValueError(f"최고 기록은 [시간, 게이지]여야 합니다: {pair!r}")
        record = Record(_amount(pair[0]), _amount(pair[1]))
        records[_stage_number(int(key))] = record
    return Progress(frozenset(_stage_number(number) for number in cleared), records)


def to_json(progress: Progress) -> dict[str, object]:
    return {
        "cleared": sorted(progress.cleared),
        "best": {
            str(number): [record.seconds, record.gauge]
            for number, record in sorted(progress.best.items())
        },
    }


# ---------------------------------------------------------------- 파일
def save(progress: Progress, path: Path = SAVE_PATH) -> bool:
    """저장 파일을 쓴다. 실패하면 로그를 남기고 False.

    임시 파일에 다 쓴 뒤 바꿔치기해, 쓰다가 끊겨도 예전 내용이 남는다.
    """
    temp = path.with_name(path.name + ".tmp")
    try:
        temp.write_text(json.dumps(to_json(progress)), encoding="utf-8")
        os.replace(temp, path)
    except OSError as error:
        _log.error("저장하지 못했습니다: %s (%s)", path, error)
        return False
    return True


def _read(path: Path) -> Progress | None:
    """저장 파일의 기록. 없거나 깨졌으면 새로 만들고, 있는데 열 수 없으면 None."""
    try:
        return from_json(json.loads(path.read_text(encoding="utf-8")))
    except FileNotFoundError:
        _log.info("저장 파일이 없어 새로 만듭니다: %s", path)
    except (ValueError, OverflowError) as error:  # 글자·JSON·내용이 깨졌다
        _log.warning("저장 파일이 깨져 새로 만듭니다: %s (%s)", path, error)
    except OSError as error:
        _log.error("저장 파일을 열 수 없습니다: %s (%s)", path, error)
        return None
    fresh = Progress()
    save(fresh, path)
    return fresh


def load(path: Path = SAVE_PATH) -> Progress:
    """화면에 보여 줄 기록. 파일을 열 수 없으면 빈 기록이다."""
    progress = _read(path)
    return Progress() if progress is None else progress


def record_clear(number: int, record: Record, path: Path = SAVE_PATH) -> bool:
    """number번 스테이지를 record로 깬 것을 저장한다. 저장했으면 True."""
    progress = _read(path)
    if progress is None:  # 열 수 없는 파일은 덮어쓰지 않는다
        return False
    return save(progress.with_clear(number, record), path)
