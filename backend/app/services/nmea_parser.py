"""NMEA文解析サービス。

pynmea2 を利用して RMC / ZDA / GGA / GSV 文を解析し、
GPS状態データを更新するための中間データを生成する。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, time as dtime
from typing import Optional

import pynmea2

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 衛星システム識別
# ---------------------------------------------------------------------------

# NMEA talker ID → 衛星システム名マッピング
_TALKER_TO_SYSTEM: dict[str, str] = {
    "GP": "GPS",
    "GL": "GLONASS",
    "GA": "Galileo",
    "GB": "BeiDou",
    "BD": "BeiDou",
    "GQ": "QZSS",
    "QZ": "QZSS",
    "GN": "GPS",       # マルチコンステレーション（GSV では個別 talker を使う）
    "SB": "SBAS",
}

# SBAS/QZSS PRN 範囲（GPS拡張 PRN として送出される場合）
# SBAS: 33-64 (WAAS/EGNOS/MSAS/GAGAN/SDCM 等)  PRN 実際値 = NMEA PRN + 87 (一部実装)
# QZSS: 193-199
_QZSS_PRN_RANGE = range(193, 200)
_SBAS_PRN_RANGE = range(33, 65)

# QZSS 衛星通称名マッピング（将来拡充しやすいよう辞書で管理）
_QZSS_NAMES: dict[int, str] = {
    193: "みちびき1号機",
    194: "みちびき2号機",
    195: "みちびき3号機",
    196: "みちびき4号機",
    199: "みちびき1R機",
}

# 衛星システム → 国旗マッピング
_SYSTEM_FLAGS: dict[str, str] = {
    "GPS": "🇺🇸",      # アメリカ
    "GLONASS": "🇷🇺",  # ロシア
    "Galileo": "🇪🇺",  # ヨーロッパ
    "BeiDou": "🇨🇳",   # 中国
    "QZSS": "🇯🇵",     # 日本
    "SBAS": "🌐",      # 複数国
    "Unknown": "❓",
}


def identify_satellite_system(talker_id: str, prn: int) -> str:
    """NMEA talker ID と PRN から衛星システム名を返す。

    Args:
        talker_id: NMEA talker ID（2文字、例: "GP", "GL"）。
        prn: 衛星PRN番号。

    Returns:
        衛星システム名文字列。
    """
    # talker_id ベースで判定
    system = _TALKER_TO_SYSTEM.get(talker_id.upper(), "Unknown")

    # GP talker でも PRN 範囲から SBAS/QZSS を上書き判定
    if system in ("GPS", "Unknown"):
        if prn in _QZSS_PRN_RANGE:
            return "QZSS"
        if prn in _SBAS_PRN_RANGE:
            return "SBAS"

    return system


def build_satellite_name(system: str, prn: int) -> str:
    """衛星システム名と PRN から人間可読の衛星名を生成する。

    Args:
        system: 衛星システム名（例: "GPS", "QZSS"）。
        prn: 衛星PRN番号。

    Returns:
        衛星通称名文字列。
    """
    if system == "QZSS":
        return _QZSS_NAMES.get(prn, f"QZSS PRN{prn:02d}")
    if system == "SBAS":
        return f"SBAS PRN{prn:02d}"
    if system == "GPS":
        return f"GPS PRN{prn:02d}"
    if system == "GLONASS":
        return f"GLONASS R{prn:02d}"
    if system == "Galileo":
        return f"Galileo E{prn:02d}"
    if system == "BeiDou":
        return f"BeiDou C{prn:02d}"
    return f"{system} PRN{prn:02d}"


def get_satellite_flag(system: str) -> str:
    """衛星システムに対応する国旗絵文字を返す。

    Args:
        system: 衛星システム名（例: "GPS", "QZSS"）。

    Returns:
        国旗絵文字。
    """
    return _SYSTEM_FLAGS.get(system, "❓")


# ---------------------------------------------------------------------------
# 解析結果データクラス
# ---------------------------------------------------------------------------

@dataclass
class ParsedRmc:
    """RMC 文の解析結果。"""

    utc_date: Optional[date] = None
    utc_time: Optional[dtime] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    speed_knots: Optional[float] = None
    course: Optional[float] = None
    is_valid: bool = False


@dataclass
class ParsedGga:
    """GGA 文の解析結果。"""

    utc_time: Optional[dtime] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    fix_quality: Optional[int] = None
    satellites_in_use: Optional[int] = None
    hdop: Optional[float] = None
    altitude: Optional[float] = None


@dataclass
class ParsedZda:
    """ZDA 文の解析結果。"""

    utc_date: Optional[date] = None
    utc_time: Optional[dtime] = None


@dataclass
class SatelliteEntry:
    """GSV から得られる1衛星エントリ。"""

    talker_id: str
    prn: int
    elevation: Optional[int]
    azimuth: Optional[int]
    snr: Optional[int]


@dataclass
class ParsedGsv:
    """GSV 文の解析結果（1文分）。"""

    satellites: list[SatelliteEntry] = field(default_factory=list)
    total_in_view: int = 0


# ---------------------------------------------------------------------------
# 解析関数
# ---------------------------------------------------------------------------

def _safe_float(value: object) -> Optional[float]:
    """None や空文字列を安全に float へ変換する。"""
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (ValueError, TypeError):
        return None


def _safe_int(value: object) -> Optional[int]:
    """None や空文字列を安全に int へ変換する。"""
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (ValueError, TypeError):
        return None


def parse_rmc(sentence: str) -> Optional[ParsedRmc]:
    """RMC 文を解析する。

    Args:
        sentence: 生 NMEA 文字列。

    Returns:
        ParsedRmc インスタンス。解析失敗時は None。
    """
    try:
        msg = pynmea2.parse(sentence)
        if not hasattr(msg, "sentence_type") or msg.sentence_type != "RMC":
            return None

        result = ParsedRmc()
        result.is_valid = getattr(msg, "status", "V") == "A"

        if msg.datestamp:
            result.utc_date = msg.datestamp
        if msg.timestamp:
            result.utc_time = msg.timestamp
        if msg.latitude is not None and msg.latitude != "":
            result.latitude = _safe_float(msg.latitude)
        if msg.longitude is not None and msg.longitude != "":
            result.longitude = _safe_float(msg.longitude)
        result.speed_knots = _safe_float(getattr(msg, "spd_over_grnd", None))
        result.course = _safe_float(getattr(msg, "true_course", None))

        return result
    except Exception as exc:
        logger.debug("RMC parse error: %s | sentence: %r", exc, sentence)
        return None


def parse_gga(sentence: str) -> Optional[ParsedGga]:
    """GGA 文を解析する。

    Args:
        sentence: 生 NMEA 文字列。

    Returns:
        ParsedGga インスタンス。解析失敗時は None。
    """
    try:
        msg = pynmea2.parse(sentence)
        if not hasattr(msg, "sentence_type") or msg.sentence_type != "GGA":
            return None

        result = ParsedGga()
        if msg.timestamp:
            result.utc_time = msg.timestamp
        result.latitude = _safe_float(getattr(msg, "latitude", None))
        result.longitude = _safe_float(getattr(msg, "longitude", None))
        result.fix_quality = _safe_int(getattr(msg, "gps_qual", None))
        result.satellites_in_use = _safe_int(getattr(msg, "num_sats", None))
        result.hdop = _safe_float(getattr(msg, "horizontal_dil", None))
        result.altitude = _safe_float(getattr(msg, "altitude", None))

        return result
    except Exception as exc:
        logger.debug("GGA parse error: %s | sentence: %r", exc, sentence)
        return None


def parse_zda(sentence: str) -> Optional[ParsedZda]:
    """ZDA 文を解析する。

    Args:
        sentence: 生 NMEA 文字列。

    Returns:
        ParsedZda インスタンス。解析失敗時は None。
    """
    try:
        msg = pynmea2.parse(sentence)
        if not hasattr(msg, "sentence_type") or msg.sentence_type != "ZDA":
            return None

        result = ParsedZda()
        if msg.datestamp:
            result.utc_date = msg.datestamp
        if msg.timestamp:
            result.utc_time = msg.timestamp
        return result
    except Exception as exc:
        logger.debug("ZDA parse error: %s | sentence: %r", exc, sentence)
        return None


def parse_gsv(sentence: str) -> Optional[ParsedGsv]:
    """GSV 文を解析する。

    Args:
        sentence: 生 NMEA 文字列。

    Returns:
        ParsedGsv インスタンス。解析失敗時は None。
    """
    try:
        msg = pynmea2.parse(sentence)
        if not hasattr(msg, "sentence_type") or msg.sentence_type != "GSV":
            return None

        talker_id = msg.talker if hasattr(msg, "talker") else "GP"
        result = ParsedGsv()
        result.total_in_view = _safe_int(getattr(msg, "num_sv_in_view", 0)) or 0

        # pynmea2 は GSV の衛星データを sv_prn_num_N, elevation_deg_N などで提供する
        for i in range(1, 5):
            prn_val = _safe_int(getattr(msg, f"sv_prn_num_{i}", None))
            if prn_val is None:
                continue
            entry = SatelliteEntry(
                talker_id=talker_id,
                prn=prn_val,
                elevation=_safe_int(getattr(msg, f"elevation_deg_{i}", None)),
                azimuth=_safe_int(getattr(msg, f"azimuth_{i}", None)),
                snr=_safe_int(getattr(msg, f"snr_{i}", None)),
            )
            result.satellites.append(entry)

        return result
    except Exception as exc:
        logger.debug("GSV parse error: %s | sentence: %r", exc, sentence)
        return None


def get_sentence_type(sentence: str) -> Optional[str]:
    """NMEA 文の sentence type を返す（パース不要な高速判定）。

    Args:
        sentence: 生 NMEA 文字列。

    Returns:
        "RMC", "GGA", "ZDA", "GSV" 等、または None。
    """
    try:
        stripped = sentence.strip()
        if not stripped.startswith("$"):
            return None
        # $GPRMC,... → フィールド0 = GPRMC → type = RMC
        field0 = stripped[1:].split(",")[0]
        return field0[2:].upper() if len(field0) > 2 else None
    except Exception:
        return None
