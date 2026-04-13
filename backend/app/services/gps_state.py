"""GPS状態のインメモリ保持サービス。

スレッドセーフに現在のGPS状態を読み書きする。
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Optional

from app.schemas.gps import FixStatus, SatelliteInfo


@dataclass
class GpsState:
    """GPS状態を保持するデータクラス。

    すべてのフィールドはオプショナル。初期値は「未取得」を表す。
    """

    # 接続状態
    gps_connected: bool = False

    # 生NMEA
    raw_nmea_latest: Optional[str] = None

    # 時刻
    utc_datetime: Optional[datetime] = None
    local_datetime: Optional[datetime] = None

    # 測位状態
    fix_status: FixStatus = "Unknown"
    fix_quality: Optional[int] = None

    # 衛星数
    satellites_in_use: Optional[int] = None
    satellites_in_view: Optional[int] = None

    # 位置
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    altitude: Optional[float] = None

    # 速度・方位
    speed_knots: Optional[float] = None
    speed_kmh: Optional[float] = None
    course: Optional[float] = None

    # 精度
    hdop: Optional[float] = None
    vdop: Optional[float] = None
    pdop: Optional[float] = None

    # 更新タイムスタンプ
    last_update_monotonic: Optional[float] = None
    last_update_system_time: Optional[datetime] = None

    # 衛星詳細
    satellites_detail: list[SatelliteInfo] = field(default_factory=list)


class GpsStateManager:
    """スレッドセーフな GPS 状態管理クラス。

    読み取りはスナップショットを返すので、ロック保持時間を最短化できる。
    """

    def __init__(self) -> None:
        self._state = GpsState()
        self._lock = threading.RLock()

    def update(self, **kwargs: object) -> None:
        """指定フィールドを更新する。

        Args:
            **kwargs: GpsState のフィールド名と値のペア。
        """
        with self._lock:
            for key, value in kwargs.items():
                if hasattr(self._state, key):
                    setattr(self._state, key, value)
                else:
                    raise AttributeError(f"GpsState has no field: {key!r}")
            self._state.last_update_monotonic = time.monotonic()
            self._state.last_update_system_time = datetime.now(timezone.utc)

    def get_snapshot(self) -> GpsState:
        """現在状態のシャローコピーを返す。

        Returns:
            GpsState のコピー。
        """
        with self._lock:
            import copy
            return copy.copy(self._state)

    def set_connected(self, connected: bool) -> None:
        """接続状態のみを更新する。"""
        with self._lock:
            self._state.gps_connected = connected

    def reset_fix(self) -> None:
        """測位関連フィールドを未測位状態にリセットする。"""
        with self._lock:
            self._state.fix_status = "No Fix"
            self._state.fix_quality = None


# アプリケーション全体で共有するシングルトン
gps_state_manager = GpsStateManager()
