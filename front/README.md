# GPS Clock Frontend

GPS時計システム向けの配信UIフロントエンドです。

- 左: アナログ形式の連続秒針時計 (SVG)
- 右: TUI風のGPS状態パネル
- 配信向けに座標情報 (緯度/経度) は表示しません

## セットアップ

1. front ディレクトリへ移動

   PowerShell:

   cd front

2. 依存関係インストール

   npm install

3. 開発サーバー起動

   npm run dev

4. ブラウザで確認

   http://127.0.0.1:5173

## バックエンドURLの変更方法

定数ファイルを編集します。

- src/app/constants.ts
  - REST_BASE_URL
  - WS_GPS_URL

初期値:

- REST: http://127.0.0.1:8000
- WS: ws://127.0.0.1:8000/ws/gps

## 画面構成

- 左カラム (約62%):
  - 計器風アナログ時計
  - 連続秒針 (requestAnimationFrame)
  - GPS LOCKED / HOLDOVER / NO FIX 状態表示

- 右カラム (約38%):
  - SYSTEM STATUS
  - RECEIVING SATELLITES
  - SIGNAL LEVEL
  - CLOCK SOURCE

## 配信向け表示ポリシー

以下は表示しません。

- 緯度
- 経度
- 高度
- 速度
- 方位
- COMポート
- 生NMEA全文

## データ取得仕様

- 初回描画時: REST API で初期状態取得
- 以後: WebSocket /ws/gps でリアルタイム更新
- WebSocket切断時: 自動再接続試行
- 衛星一覧: 定期的に /api/gps/satellites を再取得

## 今後の拡張候補

- WebSocket断続時の指数バックオフ再接続
- 状態変化アラート (音・点滅)
- フォント/表示密度の配信プリセット切替
- 時計のテーマ追加 (赤秒針 / シアン秒針)
