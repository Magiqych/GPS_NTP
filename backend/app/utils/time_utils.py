"""時刻変換ユーティリティ。"""

from __future__ import annotations

from datetime import datetime, timezone

try:
    from zoneinfo import ZoneInfo
except ImportError:
    from backports.zoneinfo import ZoneInfo  # type: ignore

import pytz


def utc_to_local(utc_dt: datetime, tz_name: str) -> datetime:
    """UTC datetime をローカルタイムゾーンの datetime に変換する。

    Args:
        utc_dt: UTC の datetime（naive または aware）。
        tz_name: ZoneInfo で解決できるタイムゾーン名（例: "Asia/Tokyo"）。

    Returns:
        指定タイムゾーンで表現した aware datetime。
    """
    if utc_dt.tzinfo is None:
        utc_dt = utc_dt.replace(tzinfo=timezone.utc)

    # まず zoneinfo を試す
    try:
        local_tz = ZoneInfo(tz_name)
        return utc_dt.astimezone(local_tz)
    except (KeyError, ValueError):
        # zoneinfo が失敗した場合は pytz で試す
        try:
            local_tz = pytz.timezone(tz_name)
            return utc_dt.astimezone(local_tz)
        except Exception:
            # どちらも失敗した場合は UTC を返す
            return utc_dt


def now_utc() -> datetime:
    """現在の UTC aware datetime を返す。"""
    return datetime.now(tz=timezone.utc)
