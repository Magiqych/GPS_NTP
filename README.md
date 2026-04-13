# GPS NTP

GPS受信データをもとに、時刻・位置・衛星情報を可視化するプロジェクトです。

- Backend: FastAPI + Serial (GPS)
- Frontend: React + Vite
- Realtime: WebSocket

## Frontend Screenshot

![Frontend Screenshot](./frontend-screenshot.png)

## Quick Start

1. プロジェクトルートで start-all.ps1 を実行
2. バックエンドとフロントエンドが起動
3. フロントエンド起動後にブラウザが自動で開く

## Project Structure

- backend: APIサーバー、GPSシリアル読み取り、NMEA解析
- front: ダッシュボードUI、WebSocketクライアント
- start-all.ps1: 起動オーケストレーション
