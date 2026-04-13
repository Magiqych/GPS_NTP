"""アプリケーション設定管理モジュール。

環境変数または .env ファイルから設定値を読み込む。
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """アプリケーション全体の設定。"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # アプリ基本設定
    app_name: str = "GPS NTP Backend"
    app_env: str = "development"

    # ログ設定
    log_level: str = "INFO"

    # GPS シリアル設定
    gps_port: str = "COM3"
    gps_baudrate: int = 9600
    gps_reconnect_interval_sec: float = 5.0
    gps_read_timeout_sec: float = 2.0

    # タイムゾーン設定
    local_timezone: str = "Asia/Tokyo"


settings = Settings()
