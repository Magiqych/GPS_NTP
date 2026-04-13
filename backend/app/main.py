"""FastAPI アプリケーションエントリポイント。

ルーター登録、lifespan イベントによる GPS 受信スレッド制御を行う。
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import gps, health, ws
from app.core.config import settings
from app.core.logging import setup_logging
from app.services.gps_reader import start_gps_reader, stop_gps_reader

setup_logging()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """アプリ起動・終了時のライフサイクル管理。

    GPS 受信スレッドをバックグラウンドで起動し、
    アプリ終了時に安全に停止する。
    """
    loop = asyncio.get_event_loop()
    start_gps_reader(loop)
    try:
        yield
    finally:
        stop_gps_reader()


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan,
)

# CORS 設定（開発環境向け。本番では適切に制限すること）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ルーター登録
app.include_router(health.router)
app.include_router(gps.router)
app.include_router(ws.router)
