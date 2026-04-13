"""WebSocket エンドポイント。

/ws/gps に接続したクライアントへ GPS 更新を push する。
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.services.websocket_manager import ws_manager

logger = logging.getLogger(__name__)

router = APIRouter(tags=["WebSocket"])


@router.websocket("/ws/gps")
async def websocket_gps(websocket: WebSocket) -> None:
    """GPS リアルタイムデータを WebSocket で配信する。

    接続後、クライアントが切断するまで受信待機する。
    GPS 状態更新は gps_reader.py 側から broadcast される。
    """
    await ws_manager.connect(websocket)
    try:
        while True:
            # クライアントからのメッセージを待機（切断検知用）
            await websocket.receive_text()
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected normally.")
    except Exception as exc:
        logger.warning("WebSocket error: %s", exc)
    finally:
        ws_manager.disconnect(websocket)
