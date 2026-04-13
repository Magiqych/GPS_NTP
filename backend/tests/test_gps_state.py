"""GpsStateManager の初期値および更新動作テスト。"""

from app.services.gps_state import GpsStateManager


def test_initial_state_defaults() -> None:
    """初期状態のデフォルト値を確認する。"""
    mgr = GpsStateManager()
    state = mgr.get_snapshot()

    assert state.gps_connected is False
    assert state.raw_nmea_latest is None
    assert state.utc_datetime is None
    assert state.fix_status == "Unknown"
    assert state.latitude is None
    assert state.satellites_detail == []


def test_update_fields() -> None:
    """update() でフィールドが正しく更新されることを確認する。"""
    mgr = GpsStateManager()
    mgr.update(gps_connected=True, latitude=35.0, longitude=135.0)
    state = mgr.get_snapshot()

    assert state.gps_connected is True
    assert state.latitude == 35.0
    assert state.longitude == 135.0


def test_update_invalid_field_raises() -> None:
    """存在しないフィールドを更新しようとすると AttributeError が発生することを確認。"""
    import pytest
    mgr = GpsStateManager()
    with pytest.raises(AttributeError):
        mgr.update(nonexistent_field=42)


def test_set_connected() -> None:
    """set_connected() が正しく動作することを確認する。"""
    mgr = GpsStateManager()
    mgr.set_connected(True)
    assert mgr.get_snapshot().gps_connected is True
    mgr.set_connected(False)
    assert mgr.get_snapshot().gps_connected is False


def test_reset_fix() -> None:
    """reset_fix() が fix_status を "No Fix" にリセットすることを確認する。"""
    mgr = GpsStateManager()
    mgr.update(fix_status="3D", fix_quality=1)
    mgr.reset_fix()
    state = mgr.get_snapshot()
    assert state.fix_status == "No Fix"
    assert state.fix_quality is None
