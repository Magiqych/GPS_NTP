"""GPS 情報 REST API エンドポイント。"""

from fastapi import APIRouter

from app.core.config import settings
from app.schemas.gps import (
    GpsCurrentResponse,
    GpsRawLatestResponse,
    GpsSatellitesResponse,
)
from app.services.gps_state import gps_state_manager

router = APIRouter(prefix="/api/gps", tags=["GPS"])


@router.get("/current", response_model=GpsCurrentResponse)
async def get_gps_current() -> GpsCurrentResponse:
    """現在の GPS 状態を返す。

    Returns:
        現在の測位情報、衛星数、速度等を含むレスポンス。
    """
    state = gps_state_manager.get_snapshot()
    return GpsCurrentResponse(
        gps_connected=state.gps_connected,
        port=settings.gps_port,
        utc_datetime=state.utc_datetime,
        local_datetime=state.local_datetime,
        fix_status=state.fix_status,
        fix_quality=state.fix_quality,
        satellites_in_use=state.satellites_in_use,
        satellites_in_view=state.satellites_in_view,
        latitude=state.latitude,
        longitude=state.longitude,
        altitude=state.altitude,
        speed_knots=state.speed_knots,
        speed_kmh=state.speed_kmh,
        course=state.course,
        hdop=state.hdop,
        vdop=state.vdop,
        pdop=state.pdop,
        raw_nmea_latest=state.raw_nmea_latest,
    )


@router.get("/satellites", response_model=GpsSatellitesResponse)
async def get_gps_satellites() -> GpsSatellitesResponse:
    """捕捉衛星の詳細一覧を返す。

    Returns:
        衛星数と各衛星の仰角・方位角・SNR 等を含むレスポンス。
    """
    state = gps_state_manager.get_snapshot()
    return GpsSatellitesResponse(
        count=len(state.satellites_detail),
        items=state.satellites_detail,
    )


@router.get("/raw/latest", response_model=GpsRawLatestResponse)
async def get_gps_raw_latest() -> GpsRawLatestResponse:
    """最新の生 NMEA 文を返す。

    Returns:
        raw_nmea_latest フィールドのみを含むレスポンス。
    """
    state = gps_state_manager.get_snapshot()
    return GpsRawLatestResponse(raw_nmea_latest=state.raw_nmea_latest)
