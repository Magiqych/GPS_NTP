"""NMEA パーサーの単体テスト。"""

import pytest

from app.services.nmea_parser import (
    build_satellite_name,
    get_sentence_type,
    identify_satellite_system,
    parse_gga,
    parse_gsv,
    parse_rmc,
    parse_zda,
)

# ---------------------------------------------------------------------------
# get_sentence_type
# ---------------------------------------------------------------------------

def test_get_sentence_type_rmc() -> None:
    assert get_sentence_type("$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6A") == "RMC"


def test_get_sentence_type_gga() -> None:
    assert get_sentence_type("$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47") == "GGA"


def test_get_sentence_type_empty() -> None:
    assert get_sentence_type("") is None


def test_get_sentence_type_invalid() -> None:
    assert get_sentence_type("INVALID") is None


# ---------------------------------------------------------------------------
# parse_rmc
# ---------------------------------------------------------------------------

VALID_RMC = "$GPRMC,123519,A,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*6A"
INVALID_STATUS_RMC = "$GPRMC,123519,V,4807.038,N,01131.000,E,022.4,084.4,230394,003.1,W*7D"


def test_parse_rmc_valid() -> None:
    result = parse_rmc(VALID_RMC)
    assert result is not None
    assert result.is_valid is True
    assert result.latitude is not None
    assert result.longitude is not None


def test_parse_rmc_void_status() -> None:
    result = parse_rmc(INVALID_STATUS_RMC)
    assert result is not None
    assert result.is_valid is False


def test_parse_rmc_garbage() -> None:
    """不正な文字列でも None を返し、例外を送出しないことを確認。"""
    result = parse_rmc("$GARBAGE,,,,,*00")
    assert result is None


# ---------------------------------------------------------------------------
# parse_gga
# ---------------------------------------------------------------------------

VALID_GGA = "$GPGGA,123519,4807.038,N,01131.000,E,1,08,0.9,545.4,M,46.9,M,,*47"


def test_parse_gga_valid() -> None:
    result = parse_gga(VALID_GGA)
    assert result is not None
    assert result.fix_quality == 1
    assert result.satellites_in_use == 8
    assert result.altitude == pytest.approx(545.4)


def test_parse_gga_garbage() -> None:
    result = parse_gga("$GARBAGE,,,,,*00")
    assert result is None


# ---------------------------------------------------------------------------
# parse_zda
# ---------------------------------------------------------------------------

VALID_ZDA = "$GPZDA,160012.71,11,03,2004,-1,00*7D"


def test_parse_zda_valid() -> None:
    result = parse_zda(VALID_ZDA)
    assert result is not None
    assert result.utc_date is not None
    assert result.utc_time is not None


def test_parse_zda_garbage() -> None:
    result = parse_zda("$GARBAGE,,,,,*00")
    assert result is None


# ---------------------------------------------------------------------------
# parse_gsv
# ---------------------------------------------------------------------------

VALID_GSV = "$GPGSV,3,1,11,03,03,111,00,04,15,270,00,06,01,010,00,13,06,292,00*74"


def test_parse_gsv_valid() -> None:
    result = parse_gsv(VALID_GSV)
    assert result is not None
    assert len(result.satellites) > 0


def test_parse_gsv_garbage() -> None:
    result = parse_gsv("$GARBAGE,,,,,*00")
    assert result is None


# ---------------------------------------------------------------------------
# identify_satellite_system / build_satellite_name
# ---------------------------------------------------------------------------

def test_identify_gps() -> None:
    assert identify_satellite_system("GP", 5) == "GPS"


def test_identify_glonass() -> None:
    assert identify_satellite_system("GL", 10) == "GLONASS"


def test_identify_qzss_by_prn() -> None:
    assert identify_satellite_system("GP", 195) == "QZSS"


def test_identify_sbas_by_prn() -> None:
    assert identify_satellite_system("GP", 40) == "SBAS"


def test_build_satellite_name_gps() -> None:
    assert build_satellite_name("GPS", 1) == "GPS PRN01"


def test_build_satellite_name_qzss_known() -> None:
    assert build_satellite_name("QZSS", 195) == "みちびき3号機"


def test_build_satellite_name_qzss_unknown() -> None:
    assert build_satellite_name("QZSS", 198) == "QZSS PRN198"


def test_build_satellite_name_sbas() -> None:
    assert build_satellite_name("SBAS", 40) == "SBAS PRN40"
