"""계단의 챌면(높이가 바뀌는 칸 경계의 세로면)과, 챌면·바닥 끝이 그 너머를 가리는 높이.

바닥 높이는 x에 따라서만 바뀌므로 높이가 바뀌는 곳은 x = X 줄이다. 그 줄까지의 x 거리를 g라 하면
광선(앞 성분 1, x 성분 ray_x)은 수직 거리 g / |ray_x|에서 줄을 넘는다. 그래서
화면 y = 지평선 + |ray_x| × 계수, 계수 = (높이 - 눈높이) × PROJ / g 이다.
계수는 띠와 상관없어 프레임마다 앞(+x)과 뒤(-x)로 한 번씩만 구하고, 띠마다 |ray_x|를 곱한다.

- 올라가는 줄(먼 쪽 바닥이 높다)만 앞면이 보인다. 앞의 줄들이 이미 가린 높이 아래는 잘라 낸다.
- 어느 줄이든 가까운·먼 바닥 가운데 높은 쪽 아래로는 그 너머가 보이지 않는다. 가림선은 앞에서부터의
  최댓값이고, 벽과 빌보드는 자기 거리까지의 가림선 아래를 그리지 않는다.
- 디딤판(윗면)은 그리지 않는다 (바닥 띠 색이 보인다).
- 비용 때문에 RISER_MAX_DIST 안의 줄만 따지고, 앞면은 RISER_STRIP_W 폭으로 묶어 그린다.
"""

import bisect
import math
import operator
from collections.abc import Sequence
from typing import NamedTuple

import pico2d
import pico2d.pico2d as pico_core

import camera as cam
import config
from map_grid import MapGrid
from painter import FULL_TINT, RectPainter, Skin, fog, load_skin, shade

TEX_STAIR_RISER = "tex_stair_riser"
HEIGHT_EPSILON = 1e-9  # 이만큼도 다르지 않은 바닥은 같은 높이다
DEPTH_EPSILON = 1e-6  # 딱 그 거리에 있는 줄은 앞에 있는 것으로 치지 않는다 (벽면과 겹친 줄)


class _Face(NamedTuple):
    """보이는 앞면 하나. low·high는 보이는 아래끝과 위끝의 계수다."""

    edge: int  # 그 방향에서 가까운 순으로 몇 번째 경계 줄인지
    gap: float  # 카메라에서 그 줄까지의 x 거리(m)
    low: float
    high: float
    shown: float  # 면 전체 높이 가운데 가려지지 않은 위쪽 비율 (0 초과 1 이하)


class _Sweep(NamedTuple):
    """한 방향의 경계 줄들 (가까운 순). 만든 뒤에는 바꾸지 않는다."""

    gaps: list[float]  # 줄까지의 x 거리(m)
    hidden: list[float]  # 그 줄까지 지났을 때 가려지는 높이의 계수
    faces: list[_Face]


_NO_SWEEP = _Sweep([], [], [])
_EDGE_OF = operator.attrgetter("edge")


def _lines_before(sweep: _Sweep, depth: float, reach: float) -> int:
    """|ray_x|가 reach인 띠에서 depth(와 RISER_MAX_DIST)보다 앞에 있는 경계 줄의 수."""
    limit = min(depth, config.RISER_MAX_DIST) - DEPTH_EPSILON
    return bisect.bisect_left(sweep.gaps, limit * reach)


class StairRisers:
    """프레임마다 prepare()로 투영한 뒤, draw()로 앞면을 그리고 occlusion()으로 가림선을 알려 준다."""

    def __init__(self, grid: MapGrid) -> None:
        heights = grid.column_h
        self._heights = heights
        self._edges = [  # 높이가 바뀌는 x 줄 (지도 안 좌표)
            x
            for x in range(1, grid.width)
            if abs(heights[x] - heights[x - 1]) > HEIGHT_EPSILON
        ]
        self._skin = load_skin(TEX_STAIR_RISER)
        self._src = pico2d.SDL_Rect(0, 0, 1, 1)
        self._dst = pico2d.SDL_Rect(0, 0, 1, 1)
        self._tint = FULL_TINT
        self._origin_y = 0.0
        self._horizon = 0.0
        self._ray_x: Sequence[float] = ()
        self._ray_y: Sequence[float] = ()
        self._ahead = _NO_SWEEP  # +x 쪽 줄
        self._behind = _NO_SWEEP  # -x 쪽 줄

    # ------------------------------------------------------------ 투영
    def prepare(
        self,
        origin_x: float,
        origin_y: float,
        eye_z: float,
        horizon: float,
        ray_x: Sequence[float],
        ray_y: Sequence[float],
    ) -> None:
        """이번 프레임의 눈(지도 안 좌표)과 띠마다의 광선 방향으로 앞뒤의 경계 줄을 투영한다."""
        self._origin_y = origin_y
        self._horizon = horizon
        self._ray_x, self._ray_y = ray_x, ray_y
        self._ahead = self._sweep(origin_x, eye_z, max(ray_x, default=0.0), True)
        self._behind = self._sweep(origin_x, eye_z, -min(ray_x, default=0.0), False)

    def _sweep(
        self, origin_x: float, eye_z: float, reach: float, ahead: bool
    ) -> _Sweep:
        """+x(ahead) 또는 -x 쪽의 줄을 가까운 순으로 훑는다. reach는 그쪽 광선의 가장 큰 |ray_x|."""
        if reach <= 0.0 or not self._edges:
            return _NO_SWEEP
        split = bisect.bisect_right(self._edges, origin_x)
        lines = self._edges[split:] if ahead else self._edges[:split][::-1]
        limit = config.RISER_MAX_DIST * reach  # 이보다 먼 줄은 어느 띠에서도 상관없다
        heights = self._heights
        sweep = _Sweep([], [], [])
        hidden = -math.inf
        for x in lines:
            gap = abs(x - origin_x)
            if gap > limit:
                break
            near, far = heights[x - 1], heights[x]
            if not ahead:
                near, far = far, near
            scale = cam.PROJ / max(gap, config.RAY_MIN_DIST)
            near_k, far_k = (near - eye_z) * scale, (far - eye_z) * scale
            low = max(near_k, hidden)
            if far > near and far_k > low:
                shown = (far_k - low) / (far_k - near_k)
                sweep.faces.append(_Face(len(sweep.gaps), gap, low, far_k, shown))
            hidden = max(hidden, near_k, far_k)
            sweep.gaps.append(gap)
            sweep.hidden.append(hidden)
        return sweep

    def occlusion(self, column: int, depth: float) -> int:
        """띠 column에서 거리 depth(m)의 것이 가려지는 화면 y. 이 아래는 보이지 않는다."""
        ray_x = self._ray_x[column]
        sweep = self._ahead if ray_x > 0.0 else self._behind
        if not sweep.gaps:
            return 0
        reach = abs(ray_x)
        count = _lines_before(sweep, depth, reach)
        if count == 0:
            return 0
        return max(0, round(self._horizon + reach * sweep.hidden[count - 1]))

    # ------------------------------------------------------------ 그리기
    def draw(self, painter: RectPainter, zbuf: Sequence[float], strip_w: int) -> None:
        """보이는 앞면을 그린다. 벽보다 먼저 그려, 가까운 벽이 모서리를 덮게 한다.

        띠를 RISER_STRIP_W 폭으로 묶어 묶음의 첫 광선으로 그린다. 벽보다 앞에 있는 면만 그리며,
        가까운 RISER_NEAR_COUNT장까지는 한 장씩, 그보다 먼 계단은 띠마다 사각형 하나로 합친다.
        """
        if not (self._ahead.faces or self._behind.faces):
            return
        group = max(1, config.RISER_STRIP_W // strip_w)
        width = group * strip_w
        near_count = config.RISER_NEAR_COUNT
        for column in range(0, len(zbuf), group):
            ray_x = self._ray_x[column]
            ahead = ray_x > 0.0
            sweep = self._ahead if ahead else self._behind
            reach = abs(ray_x)
            lines = _lines_before(sweep, zbuf[column], reach)
            seen = bisect.bisect_left(sweep.faces, lines, key=_EDGE_OF)
            left = column * strip_w
            for face in sweep.faces[: min(seen, near_count)]:
                self._draw_face(painter, face, column, ahead, left, width)
            if seen > near_count:
                first, last = sweep.faces[near_count], sweep.faces[seen - 1]
                self._draw_far(painter, first, last, reach, left, width)
        self._reset_tint()

    def _draw_face(
        self,
        painter: RectPainter,
        face: _Face,
        column: int,
        ahead: bool,
        left: int,
        width: int,
    ) -> None:
        reach = abs(self._ray_x[column])
        bottom = round(self._horizon + reach * face.low)
        top = round(self._horizon + reach * face.high)
        if top - bottom < config.RISER_MIN_PX or top <= 0 or bottom >= config.SCREEN_H:
            return
        depth = face.gap / reach
        ratio = fog(depth)
        if not config.STAIR_RISERS_TEXTURED:
            color = shade(config.RISER_COLOR, ratio)
            self._fill(painter, left, bottom, left + width, top, color)
        elif self._skin is None:
            self._draw_plain(painter, face, left, bottom, left + width, top, ratio)
        else:
            along = (self._origin_y + self._ray_y[column] * depth) % 1.0
            u = 1.0 - along if ahead else along  # +x를 보면 오른쪽이 -y
            self._tint_skin(self._skin, ratio)
            self._copy(self._skin, u, face.shown, left, bottom, width, top)

    def _draw_plain(
        self,
        painter: RectPainter,
        face: _Face,
        left: int,
        bottom: int,
        right: int,
        top: int,
        ratio: float,
    ) -> None:
        """텍스처가 없는 앞면: 회색 바탕에, 면 위쪽 RISER_NOSING_RATIO만큼 노란 띠."""
        full = (top - bottom) / face.shown  # 잘리기 전 면의 화면 높이
        nose = max(bottom, round(top - full * config.RISER_NOSING_RATIO))
        self._fill(
            painter, left, bottom, right, nose, shade(config.RISER_COLOR, ratio)
        )
        self._fill(
            painter, left, nose, right, top, shade(config.RISER_NOSING_COLOR, ratio)
        )

    def _draw_far(
        self,
        painter: RectPainter,
        first: _Face,
        last: _Face,
        reach: float,
        left: int,
        width: int,
    ) -> None:
        """먼 계단: 첫 먼 면의 보이는 아래끝부터 가장 먼 면의 위끝까지 계단색 사각형 하나."""
        bottom = round(self._horizon + reach * first.low)
        top = round(self._horizon + reach * last.high)
        color = shade(config.FLOOR_COLOR_STAIRS, fog(first.gap / reach))
        self._fill(painter, left, bottom, left + width, top, color)

    @staticmethod
    def _fill(
        painter: RectPainter,
        left: int,
        bottom: int,
        right: int,
        top: int,
        color: tuple[int, int, int],
    ) -> None:
        painter.fill(left, max(0, bottom), right, min(config.SCREEN_H, top), *color)

    def _tint_skin(self, skin: Skin, ratio: float) -> None:
        value = int(FULL_TINT * ratio)
        if self._tint != value:
            pico2d.SDL_SetTextureColorMod(skin.texture, value, value, value)
            self._tint = value

    def _copy(
        self,
        skin: Skin,
        u: float,
        shown: float,
        left: int,
        bottom: int,
        width: int,
        top: int,
    ) -> None:
        """텍스처의 세로줄 한 겹(폭 1px)에서 위쪽 shown만큼을 [bottom, top)에 늘여 그린다."""
        src, dst = self._src, self._dst
        src.x = skin.left + min(int(u * skin.frame_w), skin.frame_w - 1)
        src.h = max(1, round(skin.frame_h * shown))
        dst.x = left
        dst.y = config.SCREEN_H - top
        dst.w = width
        dst.h = top - bottom
        pico2d.SDL_RenderCopy(pico_core.renderer, skin.texture, src, dst)

    def _reset_tint(self) -> None:
        """어둡게 곱해 둔 텍스처를 원래 밝기로 되돌린다 (텍스처는 공유될 수 있다)."""
        if self._skin is not None and self._tint != FULL_TINT:
            pico2d.SDL_SetTextureColorMod(
                self._skin.texture, FULL_TINT, FULL_TINT, FULL_TINT
            )
            self._tint = FULL_TINT
