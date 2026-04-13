"""GPS関連 Pydantic スキーマ定義。"""

from __future__ import annotations

from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# 衛星情報
# ---------------------------------------------------------------------------

SatelliteSystem = Literal["GPS", "GLONASS", "Galileo", "BeiDou", "QZSS", "SBAS", "Unknown"]

FixStatus = Literal["No Fix", "2D", "3D", "Unknown"]


class SatelliteInfo(BaseModel):
    """1衛星分の情報。"""

    system: SatelliteSystem = Field(description="衛星システム識別子")
    prn: int = Field(description="衛星PRN番号")
    satellite_name: str = Field(description="衛星通称名 (例: GPS PRN01, みちびき3号機)")
    flag: str = Field(description="所属国家の国旗絵文字 (例: 🇺🇸, 🇯🇵)")
    elevation: Optional[int] = Field(default=None, description="仰角 [度]")
    azimuth: Optional[int] = Field(default=None, description="方位角 [度]")
    snr: Optional[int] = Field(default=None, description="信号強度 [dBHz]")


# ---------------------------------------------------------------------------
# GPS現在状態
# ---------------------------------------------------------------------------

class GpsCurrentResponse(BaseModel):
    """GET /api/gps/current レスポンス。"""

    gps_connected: bool = Field(description="GPSデバイス接続状態")
    port: str = Field(description="使用COMポート")
    utc_datetime: Optional[datetime] = Field(default=None, description="GPS由来のUTC日時")
    local_datetime: Optional[datetime] = Field(default=None, description="ローカル表示用日時")
    fix_status: FixStatus = Field(default="Unknown", description="測位状態")
    fix_quality: Optional[int] = Field(default=None, description="GGA fix quality (0=無効, 1=GPS, 2=DGPS)")
    satellites_in_use: Optional[int] = Field(default=None, description="使用衛星数")
    satellites_in_view: Optional[int] = Field(default=None, description="捕捉衛星数")
    latitude: Optional[float] = Field(default=None, description="緯度 [度]")
    longitude: Optional[float] = Field(default=None, description="経度 [度]")
    altitude: Optional[float] = Field(default=None, description="標高 [m]")
    speed_knots: Optional[float] = Field(default=None, description="速度 [knots]")
    speed_kmh: Optional[float] = Field(default=None, description="速度 [km/h]")
    course: Optional[float] = Field(default=None, description="進行方向 [度]")
    hdop: Optional[float] = Field(default=None, description="水平精度低下率")
    vdop: Optional[float] = Field(default=None, description="垂直精度低下率")
    pdop: Optional[float] = Field(default=None, description="位置精度低下率")
    raw_nmea_latest: Optional[str] = Field(default=None, description="最新の生NMEA文")


# ---------------------------------------------------------------------------
# 衛星一覧
# ---------------------------------------------------------------------------

class GpsSatellitesResponse(BaseModel):
    """GET /api/gps/satellites レスポンス。"""

    count: int = Field(description="捕捉衛星総数")
    items: list[SatelliteInfo] = Field(description="衛星詳細リスト")


# ---------------------------------------------------------------------------
# 生NMEA
# ---------------------------------------------------------------------------

class GpsRawLatestResponse(BaseModel):
    """GET /api/gps/raw/latest レスポンス。"""

    raw_nmea_latest: Optional[str] = Field(default=None, description="最新の生NMEA文")
