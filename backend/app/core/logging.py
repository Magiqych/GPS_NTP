"""ロギング設定モジュール。

アプリケーション全体で使用するロガーを構成する。
"""

import logging
import sys

from app.core.config import settings


def setup_logging() -> None:
    """ルートロガーおよびアプリケーションロガーを設定する。"""

    log_level = getattr(logging, settings.log_level.upper(), logging.INFO)

    formatter = logging.Formatter(
        fmt="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(log_level)

    # 重複登録を防ぐ
    if not root_logger.handlers:
        root_logger.addHandler(handler)
    else:
        root_logger.handlers.clear()
        root_logger.addHandler(handler)

    # uvicorn のログを引き継ぐ
    for name in ("uvicorn", "uvicorn.access", "uvicorn.error"):
        uv_logger = logging.getLogger(name)
        uv_logger.handlers.clear()
        uv_logger.propagate = True


def get_logger(name: str) -> logging.Logger:
    """指定した名前のロガーを返す。

    Args:
        name: ロガー名（通常は __name__ を渡す）。

    Returns:
        設定済み Logger インスタンス。
    """
    return logging.getLogger(name)
