"""WebSocket クライアント管理サービス。

接続中のすべての WebSocket クライアントへ GPS 更新を push する。
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

from fastapi import WebSocket

logger = logging.getLogger(__name__)


class WebSocketManager:
    """WebSocket コネクションプール管理クラス。"""

    def __init__(self) -> None:
        self._connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket) -> None:
        """クライアントを接続し、プールに追加する。

        Args:
            websocket: 接続された WebSocket インスタンス。
        """
        await websocket.accept()
        self._connections.append(websocket)
        logger.info("WebSocket connected. total=%d", len(self._connections))

    def disconnect(self, websocket: WebSocket) -> None:
        """クライアントをプールから削除する。

        Args:
            websocket: 切断された WebSocket インスタンス。
        """
        if websocket in self._connections:
            self._connections.remove(websocket)
        logger.info("WebSocket disconnected. total=%d", len(self._connections))

    async def broadcast(self, payload: dict[str, Any]) -> None:
        """全接続クライアントへ JSON を送信する。

        送信に失敗したクライアントは自動的に取り除く。

        Args:
            payload: 送信する辞書データ。
        """
        dead: list[WebSocket] = []
        for ws in list(self._connections):
            try:
                await ws.send_json(payload)
            except Exception as exc:
                logger.debug("WebSocket send failed (%s), removing client.", exc)
                dead.append(ws)

        for ws in dead:
            self.disconnect(ws)

    @property
    def connection_count(self) -> int:
        """現在の接続数を返す。"""
        return len(self._connections)


# アプリケーション全体で共有するシングルトン
ws_manager = WebSocketManager()
