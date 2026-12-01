"""배경: 천장과 바닥 그림. 걸은 거리에 맞춰 12프레임 시트를 넘기고, 없으면 단색 띠로 대신한다.

바닥 캐스팅은 하지 않는다. 미리 그려 둔 그림을 지평선에 맞춰 늘려 깔고, 몸을 돌리면 가로로 밀 뿐이다.

- 그림: bg_ceiling / bg_floor / bg_floor_stairs (1280 × 580). 바닥·계단 그림은 윗변이, 천장 그림은
  아랫변이 지평선이다. 눈높이가 EYE_HEIGHT일 때의 모습이라, 눈이 높거나 낮아지면 지평선을 기준으로
  세로로 늘이거나 줄인다. 그림이 화면을 다 덮지 못하면(고개를 많이 숙일 때 등) 덮을 만큼만 늘린다.
- 걷기 시트: 같은 이름에 _anim을 붙인 그림 (580px 프레임 12장을 세로로 쌓은 1280 × 6960).
  맨 아래 프레임이 한 장짜리 그림과 같고, 앞으로 걸을수록 위쪽 프레임으로 넘어간다.
  바라보는 방향으로 걸은 거리가 period(m) 쌓일 때마다 한 바퀴 돈다 (뒤로 걸으면 거꾸로 돈다).
  옆으로 걷거나 제자리에서 돌 때는 넘어가지 않는다.
- 몸 돌리기: 그림이 시선에 붙어 다니지 않고 월드에 붙어 있는 것처럼 보이게, 돌린 만큼 가로로 민다.
  왼쪽으로 돌면(yaw 증가) 월드가 오른쪽으로 쓸려 가므로 그림도 오른쪽으로 밀고, 밀려 나간 오른쪽
  끝은 왼쪽 끝에 다시 나타난다. 한 바퀴에 BG_PAN_WIDTHS_PER_TURN장(90°에 한 장)이 지나간다.
  소실점이 옆으로 옮겨 갈 뿐 타일의 원근 자체가 돌지는 않고, 그림이 되풀이되는 자리에서는
  격자선이 꺾여 보일 수 있다. 천장·바닥·계단 바닥은 같은 만큼 민다.
- 시트가 없으면 한 장짜리를, 그것도 없으면 GRADIENT_BANDS개의 단색 띠를 칠한다
  (지평선 쪽이 어둡다). 천장·바닥·계단 바닥은 따로따로 이 순서로 대신한다.
"""

import logging
import math
import os
from typing import Any, NamedTuple

import camera as cam
import config
import resource
from camera import Camera
from map_grid import MapGrid
from painter import Color, RectPainter, fog, shade

_log = logging.getLogger(__name__)


class _Layer(NamedTuple):
    """배경 그림 한 종류 (천장 / 바닥 / 계단 바닥)."""

    image: Any  # pico2d 이미지. 프레임이 세로로 쌓인 시트이거나 한 장짜리
    frame_h: int  # 프레임 하나의 높이(px)
    frames: int  # 시트의 프레임 수 (한 장짜리는 1)
    period: float  # 프레임이 한 바퀴 도는 데 걸어야 하는 거리(m)

    def source_bottom(self, travel: float) -> int:
        """걸은 거리 travel(m)에 맞는 프레임의 아랫변. 시트 맨 아래에서 위로 잰 px이다."""
        frame = math.floor(travel / self.period * self.frames) % self.frames
        return frame * self.frame_h


# 이름 → 읽은 그림. 없거나 못 읽은 것도 None으로 남겨, 그리는 동안 다시 찾지 않는다
_layers: dict[str, _Layer | None] = {}


def _read(file_name: str, frames: int, period: float) -> _Layer | None:
    """새 그림 폴더의 image/file_name.png를 frames장이 쌓인 세로 시트로 읽는다. 없으면 None."""
    path = os.path.join(config.BG_IMAGE_DIR, file_name)
    try:
        sprite = resource.find_new_sprite(path)
    except OSError as error:
        _log.warning("배경 그림 %s 을(를) 못 읽어 다른 그림으로 대신합니다: %s", path, error)
        return None
    if sprite is None:
        return None
    return _Layer(sprite.image, sprite.frame_h // frames, frames, period)


def _load_layer(name: str, period: float) -> _Layer | None:
    """name_anim(걷기 시트)을, 없으면 name(한 장짜리)을 찾는다. 둘 다 없으면 None.

    한 번 찾은 결과는 스테이지가 바뀌어도 그대로 쓴다.
    """
    if name not in _layers:
        layer = _read(name + config.BG_ANIM_SUFFIX, config.BG_ANIM_FRAMES, period)
        _layers[name] = layer if layer is not None else _read(name, 1, period)
    return _layers[name]


def _ceiling_layer() -> _Layer | None:
    return _load_layer(config.BG_CEIL_IMAGE, config.BG_CEIL_PERIOD)


def _floor_layer(on_stairs: bool) -> _Layer | None:
    """서 있는 곳이 계단이면 계단 바닥 그림, 아니면 보통 바닥 그림."""
    if on_stairs:
        return _load_layer(config.BG_STAIRS_IMAGE, config.BG_STAIRS_PERIOD)
    return _load_layer(config.BG_FLOOR_IMAGE, config.BG_FLOOR_PERIOD)


def _stretched(layer: _Layer, scale: float, region: int) -> int:
    """그림을 세로로 scale배 한 높이(px). 지평선에서 region(px)을 다 덮을 만큼은 된다."""
    return int(max(layer.frame_h * scale, region))


def _pan_shift(yaw: float) -> int:
    """몸을 돌린 만큼 그림을 오른쪽으로 밀 거리(px). 화면 폭 하나를 넘으면 처음으로 돌아온다."""
    widths = yaw / math.tau * config.BG_PAN_WIDTHS_PER_TURN
    return round(widths * config.SCREEN_W) % config.SCREEN_W


class Backdrop:
    """천장과 바닥을 그린다. 걸은 거리를 기억해 시트에서 보여 줄 프레임을 고른다."""

    def __init__(self, painter: RectPainter) -> None:
        self._painter = painter
        self._travel = 0.0  # 바라보는 방향으로 걸은 거리의 합(m). 뒤로 걸으면 줄어든다
        self._last: tuple[float, float] | None = None  # 지난 프레임의 (x, y)
        # 처음 그릴 때 읽으면 게임 도중 끊기므로, 스테이지를 시작할 때 미리 읽어 둔다
        _ceiling_layer()
        _floor_layer(False)
        _floor_layer(True)

    def draw(self, grid: MapGrid, camera: Camera, floor_color: Color) -> None:
        """지평선 아래는 바닥, 위는 천장을 깐다. 몸을 돌린 만큼 그림을 가로로 민다.

        눈높이는 카메라가 선 자리의 바닥에서 잰다. 계단에서는 눈이 단마다 따라 올라가며 그림이
        들썩이지 않게 서 있을 때의 눈높이로 잰다. floor_color는 바닥 그림이 없을 때 띠의 색이다.
        """
        self._advance(camera)
        horizon = round(camera.horizon_y)
        shift = _pan_shift(camera.yaw)
        on_stairs = grid.is_stairs(camera.x, camera.y)
        if on_stairs:
            eye = config.EYE_HEIGHT
        else:
            eye = max(camera.eye_z - grid.floor_at(camera.x, camera.y), 0.0)
        self._draw_floor(horizon, eye, on_stairs, floor_color, shift)
        self._draw_ceiling(horizon, eye, shift)

    def _advance(self, camera: Camera) -> None:
        """지난 프레임에서 바라보는 방향으로 걸은 만큼을 걸은 거리에 더한다."""
        last = self._last
        self._last = (camera.x, camera.y)
        if last is None:
            return
        forward_x, forward_y = camera.forward
        moved_x = camera.x - last[0]
        moved_y = camera.y - last[1]
        self._travel += moved_x * forward_x + moved_y * forward_y

    def _draw_floor(
        self, horizon: int, eye: float, on_stairs: bool, color: Color, shift: int
    ) -> None:
        """[0, horizon)에 바닥을 깐다. 그림은 윗변이 지평선이고, 눈이 높을수록 길게 늘어난다."""
        layer = _floor_layer(on_stairs)
        if layer is None:
            self._draw_bands(0, horizon, color, eye, horizon)
        elif horizon > 0:
            height = _stretched(layer, eye / config.EYE_HEIGHT, horizon)
            self._blit(layer, horizon - height, height, shift)

    def _draw_ceiling(self, horizon: int, eye: float, shift: int) -> None:
        """[horizon, SCREEN_H)에 천장을 깐다. 그림은 아랫변이 지평선이고, 눈이 낮을수록 늘어난다."""
        layer = _ceiling_layer()
        gap = max(config.WALL_HEIGHT - eye, 0.0)
        if layer is None:
            self._draw_bands(horizon, config.SCREEN_H, config.CEIL_COLOR, gap, horizon)
        elif horizon < config.SCREEN_H:
            scale = gap / (config.WALL_HEIGHT - config.EYE_HEIGHT)
            height = _stretched(layer, scale, config.SCREEN_H - horizon)
            self._blit(layer, horizon, height, shift)

    def _blit(self, layer: _Layer, bottom: int, height: int, shift: int) -> None:
        """지금 프레임을 화면 폭 가득, 아랫변 bottom(px)·높이 height(px)로 그린다 (밖은 SDL이 자른다).

        그림은 오른쪽으로 shift px 밀려 있다. 밀려 나간 오른쪽 끝은 왼쪽 끝에 다시 나타나므로
        두 조각으로 나눠 그린다.
        """
        image = layer.image
        source_bottom = layer.source_bottom(self._travel)
        cut = image.w * shift // config.SCREEN_W  # 그림에서 오른쪽으로 밀려 나가는 폭(px)
        pieces = (
            (0, image.w - cut, shift, config.SCREEN_W - shift),  # 밀려 나가지 않은 쪽
            (image.w - cut, cut, 0, shift),  # 왼쪽 끝에 다시 나타난 쪽
        )
        for source_left, source_width, left, width in pieces:
            if source_width > 0 and width > 0:
                image.clip_draw_to_origin(
                    source_left,
                    source_bottom,
                    source_width,
                    layer.frame_h,
                    left,
                    bottom,
                    width,
                    height,
                )

    def _draw_bands(
        self, bottom: int, top: int, color: Color, height_gap: float, horizon: int
    ) -> None:
        """그림이 없을 때: [bottom, top) 영역을 GRADIENT_BANDS개의 단색 띠로 나눠 칠한다.

        띠 가운데 줄이 지평선에서 r px 떨어져 있으면, 그 줄은 높이 차 height_gap(m)인 면을
        height_gap × PROJ / r m 앞에서 본 것이다. 그 거리로 어둡게 한다.
        """
        span = top - bottom
        if span <= 0:
            return
        bands = config.GRADIENT_BANDS
        for band in range(bands):
            low = bottom + span * band // bands
            high = bottom + span * (band + 1) // bands
            middle = (low + high) / 2
            gap_px = max(abs(middle - horizon), 1.0)
            red, green, blue = shade(color, fog(height_gap * cam.PROJ / gap_px))
            self._painter.fill(0, low, config.SCREEN_W, high, red, green, blue)
