"""M 디버그: 위에서 내려다본 격자 지도를 화면 오른쪽 아래에 그린다.

+x가 오른쪽, +y가 위쪽이다. 세로로는 지도 전체를, 가로로는 플레이어 둘레 몇 칸만 보인다.
벽은 레이캐스터와 같은 단색, 바닥과 계단은 미니맵 색으로 칠한다. 바닥은 낮을수록 어둡고,
계단은 한 칸 걸러 밝은 줄무늬다. 줄마다 같은 색이 이어지는 칸은 사각형 하나로 묶어 그린다.
에스컬레이터와 무빙워크 칸에는 태워 나르는 방향의 화살표를 그린다 (멈춘 라인은 없다).
B(충돌 원 표시)를 켜면 플레이어와 오브젝트의 충돌 원도 그린다.
F10(높이 디버그)을 켜면 칸을 크게 그리고, 줄마다 바닥 높이(m)를 숫자로 적는다.
(바닥 높이는 x에 따라서만 바뀌어 줄마다 한 번이면 된다.)
"""

from collections.abc import Iterable, Sequence
from typing import NamedTuple

from pico2d import draw_circle, draw_line

import config
import gfx
import text
from camera import Camera
from map_grid import EMPTY, MapGrid
from raycaster import Color, wall_colors
from util import clamp

Circle = tuple[float, float, float]  # 월드 x, y, 반지름(m)


class _View(NamedTuple):
    """이번에 그릴 미니맵의 모양."""

    cell: int  # 한 칸 크기(px)
    cols: int  # 보이는 열 수
    left: int  # 왼쪽 끝 화면 x
    first: int  # 맨 왼쪽에 보이는 열 (지도 안 열 번호)


def color_runs(colors: Sequence[Color]) -> list[tuple[int, int, Color]]:
    """같은 색이 이어지는 구간들: (시작, 끝(미포함), 색)."""
    runs: list[tuple[int, int, Color]] = []
    start = 0
    for index in range(1, len(colors) + 1):
        if index == len(colors) or colors[index] != colors[start]:
            runs.append((start, index, colors[start]))
            start = index
    return runs


def _lighten(color: Color, amount: float) -> Color:
    red, green, blue = (int(clamp(0, channel + amount, 255)) for channel in color)
    return red, green, blue


class Minimap:
    def __init__(self, grid: MapGrid) -> None:
        self.grid = grid
        self._colors = wall_colors(grid)
        self._lowest = min(
            (height for height in grid.floor_h if height is not None), default=0.0
        )
        self._bottom = config.MINIMAP_MARGIN

    # ------------------------------------------------------------ 그리기
    def draw(
        self,
        camera: Camera,
        objects: Iterable[Circle] = (),
        show_bb: bool = False,
        show_heights: bool = False,
    ) -> None:
        """objects: 점으로 찍을 오브젝트의 충돌 원. show_bb면 원 테두리도,
        show_heights면 칸을 크게 해서 줄마다 바닥 높이를 함께 그린다."""
        view = self._view(camera.x, show_heights)
        self._draw_cells(view)
        self._draw_arrows(view)
        if show_heights:
            self._draw_heights(view)
        for x, y, radius in objects:
            self._draw_object(view, x, y, radius, show_bb)
        self._draw_player(view, camera, show_bb)

    def _view(self, world_x: float, show_heights: bool) -> _View:
        """플레이어를 가운데 두되 지도 끝에서는 멈춘다."""
        if show_heights:
            cell, limit = config.MINIMAP_DEBUG_CELL_PX, config.MINIMAP_DEBUG_VIEW_COLS
        else:
            cell, limit = config.MINIMAP_CELL_PX, config.MINIMAP_VIEW_COLS
        cols = min(limit, self.grid.width)
        local = int(world_x - self.grid.x_min)
        first = int(clamp(0, local - cols // 2, self.grid.width - cols))
        left = config.SCREEN_W - config.MINIMAP_MARGIN - cols * cell
        return _View(cell, cols, left, first)

    def _cell_color(self, index: int) -> Color:
        code = self.grid.cells[index]
        if code != EMPTY:
            return self._colors[code]
        height = self.grid.floor_h[index]
        lift = (height - self._lowest) * config.MINIMAP_HEIGHT_LIFT
        if not self.grid.stairs[index]:
            return _lighten(config.MINIMAP_FLOOR_COLOR, lift)
        if index % self.grid.width % 2:  # 홀수 열은 밝은 줄무늬
            lift += config.MINIMAP_STRIPE_LIFT
        return _lighten(config.MINIMAP_STAIRS_COLOR, lift)

    def _draw_cells(self, view: _View) -> None:
        cell = view.cell
        for row in range(self.grid.height):
            base = row * self.grid.width + view.first
            colors = [self._cell_color(base + offset) for offset in range(view.cols)]
            bottom = self._bottom + row * cell
            for start, end, color in color_runs(colors):
                gfx.fill_box(
                    view.left + start * cell,
                    bottom,
                    view.left + end * cell,
                    bottom + cell,
                    color,
                )

    def _draw_arrows(self, view: _View) -> None:
        """태워 나르는 칸마다 미는 방향(+x 또는 -x)을 가리키는 꺾쇠를 그린다."""
        grid = self.grid
        half = view.cell // 3  # 꺾쇠의 가운데에서 끝까지(px)
        red, green, blue = config.MINIMAP_ARROW_COLOR
        for zone in grid.zones:
            if zone.push == 0.0:
                continue
            tip = half if zone.push > 0.0 else -half
            first = max(zone.x0 - grid.x_min, view.first)
            last = min(zone.x1 - grid.x_min, view.first + view.cols)
            for column in range(first, last):
                x = view.left + (column - view.first) * view.cell + view.cell // 2
                for cy in range(zone.y0, zone.y1):
                    y = self._bottom + (cy - grid.y_min) * view.cell + view.cell // 2
                    draw_line(x - tip, y + half, x + tip, y, red, green, blue)
                    draw_line(x - tip, y - half, x + tip, y, red, green, blue)

    def _draw_heights(self, view: _View) -> None:
        """보이는 열마다 바닥 높이를 그 열의 가장 위 바닥 칸에 적는다."""
        grid = self.grid
        for offset in range(view.cols):
            column = view.first + offset
            for row in range(grid.height - 1, -1, -1):
                height = grid.floor_h[row * grid.width + column]
                if height is None:
                    continue
                text.draw(
                    f"{height:.1f}",
                    view.left + offset * view.cell + view.cell // 2,
                    self._bottom + row * view.cell + view.cell // 2,
                    config.MINIMAP_HEIGHT_TEXT_SIZE,
                    config.MINIMAP_HEIGHT_TEXT_COLOR,
                    align="center",
                )
                break

    def _to_screen(self, view: _View, x: float, y: float) -> tuple[int, int]:
        screen_x = view.left + (x - self.grid.x_min - view.first) * view.cell
        screen_y = self._bottom + (y - self.grid.y_min) * view.cell
        return int(screen_x), int(screen_y)

    def _draw_object(
        self, view: _View, x: float, y: float, radius: float, show_bb: bool
    ) -> None:
        screen_x, screen_y = self._to_screen(view, x, y)
        if not view.left <= screen_x < view.left + view.cols * view.cell:
            return
        red, green, blue = config.MINIMAP_OBJECT_COLOR
        draw_circle(
            screen_x, screen_y, config.MINIMAP_OBJECT_PX, red, green, blue, 255, True
        )
        if show_bb:
            self._draw_ring(screen_x, screen_y, radius * view.cell)

    def _draw_player(self, view: _View, camera: Camera, show_bb: bool) -> None:
        screen_x, screen_y = self._to_screen(view, camera.x, camera.y)
        forward_x, forward_y = camera.forward
        length = config.MINIMAP_VIEW_LINE * view.cell
        red, green, blue = config.MINIMAP_PLAYER_COLOR
        draw_line(
            screen_x,
            screen_y,
            int(screen_x + forward_x * length),
            int(screen_y + forward_y * length),
            red,
            green,
            blue,
        )
        draw_circle(
            screen_x, screen_y, config.MINIMAP_PLAYER_PX, red, green, blue, 255, True
        )
        if show_bb:
            self._draw_ring(screen_x, screen_y, config.PLAYER_RADIUS * view.cell)

    @staticmethod
    def _draw_ring(screen_x: int, screen_y: int, radius_px: float) -> None:
        """충돌 원 테두리 (반지름 radius_px px)."""
        pixels = max(1, round(radius_px))
        red, green, blue = config.DEBUG_BB_COLOR
        draw_circle(screen_x, screen_y, pixels, red, green, blue, 255, False)
