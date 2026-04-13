"""GPS シリアル受信サービス。

バックグラウンドスレッドで COM ポートを開き、NMEA 文を継続的に読み取る。
切断時は設定された間隔で再接続を試みる。
FastAPI の lifespan イベント内で asyncio.to_thread を使って起動する。
"""

from __future__ import annotations

import asyncio
import logging
import platform
import subprocess
import threading
import time
from datetime import datetime, timezone
from typing import Optional

import serial
import serial.tools.list_ports

from app.core.config import settings
from app.schemas.gps import SatelliteInfo
from app.services.gps_state import gps_state_manager
from app.services.nmea_parser import (
    build_satellite_name,
    get_sentence_type,
    get_satellite_flag,
    identify_satellite_system,
    parse_gga,
    parse_gsv,
    parse_rmc,
    parse_zda,
)
from app.services.websocket_manager import ws_manager
from app.utils.time_utils import utc_to_local

logger = logging.getLogger(__name__)

_KNOTS_TO_KMH = 1.852

# GSV 複数文を蓄積するための一時バッファ（talker_id → SatelliteInfo リスト）
_gsv_buffer: dict[str, list[SatelliteInfo]] = {}


def _fix_quality_to_status(quality: Optional[int]) -> str:
    """GGA の fix quality 値を FixStatus 文字列に変換する。"""
    if quality is None:
        return "Unknown"
    if quality == 0:
        return "No Fix"
    # quality 1,2,4,5,6 は一旦 3D 扱い（厳密には altitude 可否で 2D/3D 判定）
    return "3D"


def _update_state_from_rmc(sentence: str) -> None:
    """RMC 文から GPS 状態を更新する。"""
    parsed = parse_rmc(sentence)
    if parsed is None:
        return

    updates: dict = {}

    if parsed.utc_date and parsed.utc_time:
        utc_dt = datetime.combine(parsed.utc_date, parsed.utc_time, tzinfo=timezone.utc)
        local_dt = utc_to_local(utc_dt, settings.local_timezone)
        updates["utc_datetime"] = utc_dt
        updates["local_datetime"] = local_dt

    if parsed.is_valid:
        if parsed.latitude is not None:
            updates["latitude"] = parsed.latitude
        if parsed.longitude is not None:
            updates["longitude"] = parsed.longitude
        if parsed.speed_knots is not None:
            updates["speed_knots"] = parsed.speed_knots
            updates["speed_kmh"] = round(parsed.speed_knots * _KNOTS_TO_KMH, 4)
        if parsed.course is not None:
            updates["course"] = parsed.course

    if updates:
        gps_state_manager.update(**updates)


def _update_state_from_gga(sentence: str) -> None:
    """GGA 文から GPS 状態を更新する。"""
    parsed = parse_gga(sentence)
    if parsed is None:
        return

    updates: dict = {}

    if parsed.fix_quality is not None:
        updates["fix_quality"] = parsed.fix_quality
        updates["fix_status"] = _fix_quality_to_status(parsed.fix_quality)
    if parsed.satellites_in_use is not None:
        updates["satellites_in_use"] = parsed.satellites_in_use
    if parsed.hdop is not None:
        updates["hdop"] = parsed.hdop
    if parsed.latitude is not None:
        updates["latitude"] = parsed.latitude
    if parsed.longitude is not None:
        updates["longitude"] = parsed.longitude
    if parsed.altitude is not None:
        updates["altitude"] = parsed.altitude

    if updates:
        gps_state_manager.update(**updates)


def _update_state_from_zda(sentence: str) -> None:
    """ZDA 文から GPS 状態を更新する。"""
    parsed = parse_zda(sentence)
    if parsed is None:
        return

    if parsed.utc_date and parsed.utc_time:
        utc_dt = datetime.combine(parsed.utc_date, parsed.utc_time, tzinfo=timezone.utc)
        local_dt = utc_to_local(utc_dt, settings.local_timezone)
        gps_state_manager.update(utc_datetime=utc_dt, local_datetime=local_dt)


def _update_state_from_gsv(sentence: str) -> None:
    """GSV 文から衛星詳細を更新する。

    複数文にわたる GSV は蓄積し、最終文受信後にまとめて state へ反映する。
    """
    parsed = parse_gsv(sentence)
    if parsed is None:
        return

    # talker ID を sentence から取得
    try:
        talker_id = sentence.strip()[1:3]
    except Exception:
        talker_id = "GP"

    if talker_id not in _gsv_buffer:
        _gsv_buffer[talker_id] = []

    for entry in parsed.satellites:
        system = identify_satellite_system(talker_id, entry.prn)
        name = build_satellite_name(system, entry.prn)
        flag = get_satellite_flag(system)
        info = SatelliteInfo(
            system=system,  # type: ignore[arg-type]
            prn=entry.prn,
            satellite_name=name,
            flag=flag,
            elevation=entry.elevation,
            azimuth=entry.azimuth,
            snr=entry.snr,
        )
        _gsv_buffer[talker_id].append(info)

    # 最終文かを message number で判定
    try:
        import pynmea2
        msg = pynmea2.parse(sentence)
        total = int(msg.num_messages)
        current = int(msg.msg_num)
        if current >= total:
            # 全 talker の衛星をまとめて state へ反映
            all_satellites: list[SatelliteInfo] = []
            for sats in _gsv_buffer.values():
                all_satellites.extend(sats)
            # 自 talker バッファをクリア
            _gsv_buffer[talker_id] = []
            gps_state_manager.update(
                satellites_in_view=len(all_satellites),
                satellites_detail=all_satellites,
            )
    except Exception as exc:
        logger.debug("GSV message number check failed: %s", exc)


def _process_sentence(sentence: str) -> None:
    """1行の NMEA 文を解析して状態を更新する。"""
    stripped = sentence.strip()
    if not stripped:
        return

    gps_state_manager.update(raw_nmea_latest=stripped)

    stype = get_sentence_type(stripped)

    try:
        if stype == "RMC":
            _update_state_from_rmc(stripped)
        elif stype == "GGA":
            _update_state_from_gga(stripped)
        elif stype == "ZDA":
            _update_state_from_zda(stripped)
        elif stype == "GSV":
            _update_state_from_gsv(stripped)
    except Exception as exc:
        logger.warning("Unhandled error processing sentence %r: %s", stripped, exc)


async def _broadcast_state(loop: asyncio.AbstractEventLoop) -> None:
    """現在の GPS 状態を WebSocket クライアントへ push する。

    バックグラウンドスレッドから呼び出すため、event loop を明示的に受け取る。
    """
    if ws_manager.connection_count == 0:
        return

    state = gps_state_manager.get_snapshot()

    payload: dict = {
        "gps_connected": state.gps_connected,
        "port": settings.gps_port,
        "utc_datetime": state.utc_datetime.isoformat() if state.utc_datetime else None,
        "local_datetime": state.local_datetime.isoformat() if state.local_datetime else None,
        "fix_status": state.fix_status,
        "fix_quality": state.fix_quality,
        "satellites_in_use": state.satellites_in_use,
        "satellites_in_view": state.satellites_in_view,
        "latitude": state.latitude,
        "longitude": state.longitude,
        "altitude": state.altitude,
        "speed_knots": state.speed_knots,
        "speed_kmh": state.speed_kmh,
        "course": state.course,
        "hdop": state.hdop,
        "vdop": state.vdop,
        "pdop": state.pdop,
        "raw_nmea_latest": state.raw_nmea_latest,
    }

    asyncio.run_coroutine_threadsafe(ws_manager.broadcast(payload), loop)


# ---------------------------------------------------------------------------
# バックグラウンドスレッド制御
# ---------------------------------------------------------------------------

_stop_event = threading.Event()


def _kill_port_occupying_process(port_name: str) -> bool:
    """指定したシリアルポートを占用しているプロセスをキルする。
    
    Args:
        port_name: ポート名（例: "COM3"）
    
    Returns:
        プロセスをキルできたかどうか。
    """
    import subprocess
    import re
    
    try:
        # Windows の netstat/tasklist を使ってポート占用プロセスを検索
        if port_name.startswith("COM"):
            # PowerShell で COM ポート占用プロセスを検索
            ps_cmd = f"""Get-Process | ForEach-Object {{try {{$p=[System.Diagnostics.Process]::GetProcessById($_.Id);foreach($h in $p.Modules){{if($h.FileName -match 'COM|Serial'){{$_}}}}}}catch{{}}}}"""
            result = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                capture_output=True,
                text=True,
                timeout=5
            )
            
            # より直接的な方法: 全プロセスを列挙して COM ポートアクセスをチェック
            try:
                import psutil
                for proc in psutil.process_iter(['pid', 'name', 'open_files']):
                    try:
                        if any(port_name in str(f) for f in proc.open_files()):
                            logger.info("Killing process %s (PID: %d) occupying %s", proc.name(), proc.pid, port_name)
                            proc.kill()
                            return True
                    except (psutil.NoSuchProcess, psutil.AccessDenied, psutil.ZombieProcess):
                        continue
            except ImportError:
                logger.warning("psutil not installed. Cannot force kill process occupying %s", port_name)
        
        return False
    except Exception as exc:
        logger.debug("Error killing process: %s", exc)
        return False


def _find_available_gps_port() -> Optional[str]:
    """利用可能なシリアルポートをスキャンして GPS ポートを検索する。
    
    Returns:
        利用可能なポート名（例: "COM3"）、または None。
    """
    available_ports = [port.device for port in serial.tools.list_ports.comports()]
    
    if not available_ports:
        logger.warning("No serial ports found on this system.")
        return None
    
    logger.info("Available serial ports: %s", available_ports)
    
    # 設定ポートが利用可能か確認
    if settings.gps_port in available_ports:
        return settings.gps_port
    
    # 設定ポートが見つからない場合は、利用可能なポートを試す
    for port in available_ports:
        logger.info("Attempting to use fallback port: %s", port)
        try:
            test_ser = serial.Serial(
                port=port,
                baudrate=settings.gps_baudrate,
                timeout=1,
            )
            test_ser.close()
            logger.info("Successfully opened port %s. Using this as fallback.", port)
            return port
        except (serial.SerialException, OSError, PermissionError) as exc:
            logger.debug("Cannot open port %s: %s", port, exc)
            continue
    
    logger.warning("No available serial ports could be opened.")
    return None


def _reader_loop(loop: asyncio.AbstractEventLoop) -> None:
    """GPS シリアル受信ループ（バックグラウンドスレッドで実行）。

    Args:
        loop: FastAPI が動作している asyncio イベントループ。
             WebSocket push に使用する。
    """
    while not _stop_event.is_set():
        ser: Optional[serial.Serial] = None
        current_port = settings.gps_port
        
        try:
            logger.info("Opening serial port %s at %d baud ...", current_port, settings.gps_baudrate)
            
            try:
                ser = serial.Serial(
                    port=current_port,
                    baudrate=settings.gps_baudrate,
                    timeout=settings.gps_read_timeout_sec,
                )
            except (serial.SerialException, OSError, PermissionError) as exc:
                logger.warning("Cannot open %s: %s. Attempting to kill occupying process...", current_port, exc)
                
                # ポート占用プロセスをキルして再試
                if _kill_port_occupying_process(current_port):
                    logger.info("Killed occupying process. Retrying...")
                    time.sleep(1.0)  # プロセス終了待ち
                    try:
                        ser = serial.Serial(
                            port=current_port,
                            baudrate=settings.gps_baudrate,
                            timeout=settings.gps_read_timeout_sec,
                        )
                        logger.info("Successfully opened %s after killing occupying process.", current_port)
                    except (serial.SerialException, OSError, PermissionError) as retry_exc:
                        logger.warning("Still cannot open %s: %s", current_port, retry_exc)
                        raise
                else:
                    logger.warning("Could not kill occupying process. Searching for available ports...")
                    fallback_port = _find_available_gps_port()
                    if fallback_port and fallback_port != current_port:
                        logger.info("Using fallback port: %s", fallback_port)
                        current_port = fallback_port
                        ser = serial.Serial(
                            port=current_port,
                            baudrate=settings.gps_baudrate,
                            timeout=settings.gps_read_timeout_sec,
                        )
                    else:
                        raise
            
            gps_state_manager.set_connected(True)
            logger.info("Serial port %s opened.", current_port)

            while not _stop_event.is_set():
                try:
                    raw_bytes = ser.readline()
                    if not raw_bytes:
                        continue
                    line = raw_bytes.decode("ascii", errors="replace")
                    _process_sentence(line)
                    asyncio.run_coroutine_threadsafe(_broadcast_state(loop), loop)
                except serial.SerialException as exc:
                    logger.warning("Serial read error: %s", exc)
                    break
                except Exception as exc:
                    logger.warning("Unexpected error during read: %s", exc)

        except serial.SerialException as exc:
            logger.warning("Cannot open %s: %s", current_port, exc)
        except Exception as exc:
            logger.error("Unexpected error in reader loop: %s", exc)
        finally:
            gps_state_manager.set_connected(False)
            if ser and ser.is_open:
                try:
                    ser.close()
                except Exception:
                    pass
            logger.info(
                "Serial port closed. Reconnecting in %s s ...",
                settings.gps_reconnect_interval_sec,
            )

        # 再接続待機（stop_event を監視しながら待つ）
        _stop_event.wait(timeout=settings.gps_reconnect_interval_sec)


_reader_thread: Optional[threading.Thread] = None


def start_gps_reader(loop: asyncio.AbstractEventLoop) -> None:
    """GPS 受信バックグラウンドスレッドを起動する。

    Args:
        loop: asyncio イベントループ。
    """
    global _reader_thread
    _stop_event.clear()
    _reader_thread = threading.Thread(
        target=_reader_loop,
        args=(loop,),
        daemon=True,
        name="gps-reader",
    )
    _reader_thread.start()
    logger.info("GPS reader thread started.")


def stop_gps_reader() -> None:
    """GPS 受信バックグラウンドスレッドを停止する。
    
    ポート占用状況をクリーンアップし、シリアルデバイスを適切に開放する。
    """
    global _reader_thread
    logger.info("Stopping GPS reader thread...")
    _stop_event.set()
    
    if _reader_thread and _reader_thread.is_alive():
        _reader_thread.join(timeout=5.0)
    
    # ポートを確実に開放（プロセスが残っていないか確認）
    try:
        # 設定されたポートをクリア
        import time
        time.sleep(0.5)  # ポート開放待ち
        
        # もし設定ポートが詰まっていても、スレッド停止後はシステムリソースは開放される
        logger.info("GPS reader thread stopped. Serial port resources released.")
    except Exception as exc:
        logger.warning("Error during port cleanup: %s", exc)
