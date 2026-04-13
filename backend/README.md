# GPS NTP Backend

GPS デバイス（NMEA 出力）から時刻・測位情報を受信し、
REST API および WebSocket でリアルタイム配信する FastAPI バックエンドです。

---

## ディレクトリ構成

```
backend/
  app/
    __init__.py
    main.py                  # FastAPI アプリ本体
    core/
      config.py              # 環境変数管理
      logging.py             # ロギング設定
    api/
      routes/
        health.py            # GET /health
        gps.py               # GET /api/gps/*
        ws.py                # WS  /ws/gps
    schemas/
      gps.py                 # Pydantic モデル
    services/
      gps_reader.py          # シリアル受信バックグラウンドスレッド
      gps_state.py           # インメモリ状態管理
      nmea_parser.py         # NMEA 文解析
      websocket_manager.py   # WebSocket クライアント管理
    utils/
      time_utils.py          # 時刻変換ユーティリティ
  tests/
    test_health.py
    test_gps_state.py
    test_nmea_parser.py
  .env.example
  requirements.txt
  run.py
  README.md
```

---

## セットアップ方法

### 前提条件

- Python 3.12 以上
- Windows 11 推奨
- GPS デバイスが COM3 に接続済み（未接続でも API は起動可能）

### 1. 仮想環境の作成

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 2. パッケージのインストール

```powershell
pip install -r requirements.txt
```

### 3. 環境変数の設定

```powershell
copy .env.example .env
# .env を編集して GPS_PORT などを適宜変更する
```

---

## 起動方法

```powershell
# backend/ ディレクトリで実行
python run.py
```

または uvicorn を直接指定する場合:

```powershell
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

起動後、ブラウザで `http://localhost:8000/docs` を開くと Swagger UI が使えます。

---

## API 一覧

| メソッド | パス                  | 説明                         |
|----------|----------------------|------------------------------|
| GET      | /health              | 死活確認                     |
| GET      | /api/gps/current     | 現在の GPS 状態（測位・速度等） |
| GET      | /api/gps/satellites  | 捕捉衛星詳細一覧             |
| GET      | /api/gps/raw/latest  | 最新の生 NMEA 文             |

### レスポンス例: GET /api/gps/current

```json
{
  "gps_connected": true,
  "port": "COM3",
  "utc_datetime": "2026-04-13T12:34:56Z",
  "local_datetime": "2026-04-13T21:34:56+09:00",
  "fix_status": "3D",
  "fix_quality": 1,
  "satellites_in_use": 8,
  "satellites_in_view": 14,
  "latitude": 35.0,
  "longitude": 135.0,
  "altitude": 12.3,
  "speed_knots": 0.1,
  "speed_kmh": 0.1852,
  "course": 180.0,
  "hdop": 0.9,
  "vdop": null,
  "pdop": null,
  "raw_nmea_latest": "$GPRMC,..."
}
```

---

## WebSocket 接続先

```
ws://localhost:8000/ws/gps
```

接続後、GPS 状態が更新されるたびに `/api/gps/current` と同等の JSON が push されます。

### 簡易接続テスト（Python）

```python
import asyncio
import websockets

async def main():
    async with websockets.connect("ws://localhost:8000/ws/gps") as ws:
        while True:
            msg = await ws.recv()
            print(msg)

asyncio.run(main())
```

---

## テストの実行

```powershell
# backend/ ディレクトリで実行
pytest tests/ -v
```

---

## よくあるトラブル

### COM3 が開けない

- デバイスマネージャーで GPS デバイスのポート番号を確認し、`.env` の `GPS_PORT` を変更してください。
- 他のアプリ（PuTTY、u-center 等）がポートを占有していないか確認してください。
- COM3 が開けなくても FastAPI アプリ自体は起動し、API はエラーを返さず `gps_connected: false` で応答します。

### GPS 未測位（fix_status が "No Fix" のまま）

- GPS アンテナが空の見える場所にあるか確認してください。
- 屋内では測位に時間がかかります。`satellites_in_view` が 0 の場合は NMEA が届いていない可能性があります。

### NMEA が来ない

- ボーレートが合っているか確認してください（多くの GPS モジュールは 9600 bps）。
- `LOG_LEVEL=DEBUG` に設定して起動すると、受信行がログに出力されます。
- シリアルターミナル（PuTTY 等）で直接 COM3 を開いてデータが来ているか確認してください。

---

## 今後の拡張候補

- **SQLite 保存**: 測位履歴を SQLite に永続化（SQLAlchemy + alembic）
- **みちびき通称名対応強化**: `nmea_parser.py` の `_QZSS_NAMES` 辞書を拡充
- **フロントエンド接続**: React / Vue.js 等から WebSocket で地図表示
- **GPS 時刻補正ロジック強化**: PPS 信号との連携、NTP サーバー機能の追加
- **GSM/LTE 対応 GNSS**: U-blox 等の独自バイナリプロトコル対応
