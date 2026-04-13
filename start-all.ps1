#requires -Version 5.1
<#
.SYNOPSIS
バックエンドを起動してから、フロントエンドを起動するスクリプト。

.DESCRIPTION
GPS NTP プロジェクト用スタートアップスクリプト。
1. バックエンド（FastAPI/uvicorn）をバックグラウンドで起動
2. バックエンドのヘルスチェックで起動確認
3. フロントエンド（Vite 開発サーバー）を起動

.EXAMPLE
PS> .\start-all.ps1

.NOTES
実行前に npm install と Python venv の作成が完了していることを確認してください。
#>

param(
    [switch]$SkipHealthCheck
)

# エラーが発生したら停止
$ErrorActionPreference = "Stop"

# スクリプトの実行ディレクトリをプロジェクトルートに設定
$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

Write-Host "===============================================" -ForegroundColor Cyan
Write-Host "GPS NTP Startup Script" -ForegroundColor Cyan
Write-Host "===============================================" -ForegroundColor Cyan
Write-Host ""

# ========================================
# COM3 ポート占用プロセスの開放
# ========================================
Write-Host "[0/4] COM3 ポートの状態確認..." -ForegroundColor Yellow

try {
    $portName = "COM3"
    $portOpen = $false
    
    # COM3 が開けるか試す
    try {
        $testPort = [System.IO.Ports.SerialPort]::new($portName)
        $testPort.Open()
        $testPort.Close()
        $portOpen = $true
        Write-Host "✓ COM3 ポートは利用可能です" -ForegroundColor Green
    }
    catch {
        Write-Host "⚠️  COM3 が使用中です。占用プロセスをキル中..." -ForegroundColor Yellow
        
        # psutil があれば Python で確認・キル
        try {
            python -c "
import psutil
for proc in psutil.process_iter(['pid', 'name', 'open_files']):
    try:
        files = [str(f) for f in proc.open_files()]
        if any('COM3' in str(f) for f in files):
            print(f'Killing {proc.name()} (PID: {proc.pid})')
            proc.kill()
    except:
        pass
" 2>$null
            
            Start-Sleep -Seconds 1
            
            # 再度試す
            try {
                $testPort = [System.IO.Ports.SerialPort]::new($portName)
                $testPort.Open()
                $testPort.Close()
                $portOpen = $true
                Write-Host "✓ COM3 ポートを開放しました" -ForegroundColor Green
            }
            catch {
                Write-Host "⚠️  COM3 を開放できませんでしたが、継続します..." -ForegroundColor Yellow
            }
        }
        catch {
            Write-Host "⚠️  占用プロセスの自動キルに失敗。継続します..." -ForegroundColor Yellow
        }
    }
}
catch {
    Write-Host "⚠️  COM3 チェックでエラー" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "[1/4] バックエンドを起動しています..." -ForegroundColor Yellow
$backendDir = Join-Path -Path $projectRoot -ChildPath "backend"
$pythonExe = Join-Path -Path $projectRoot -ChildPath ".venv\Scripts\python.exe"

# 仮想環境の Python が存在するか確認
if (-not (Test-Path $pythonExe)) {
    Write-Host "❌ エラー: 仮想環境が見つかりません。" -ForegroundColor Red
    Write-Host "以下を実行してください: python -m venv .venv" -ForegroundColor Red
    exit 1
}

# venv の Python を直接使ってバックエンドをバックグラウンド起動（Start-Job内でのvenv activate問題を回避）
$backendJob = Start-Job -ScriptBlock {
    param($pythonExe, $backendDir)
    Set-Location $backendDir
    & $pythonExe run.py
} -ArgumentList $pythonExe, $backendDir -Name "GPS-NTP-Backend"

Write-Host "✓ バックエンドジョブを開始しました（ID: $($backendJob.Id)）" -ForegroundColor Green

# ========================================
# ヘルスチェック
# ========================================
if (-not $SkipHealthCheck) {
    Write-Host ""
    Write-Host "[2/4] バックエンドの起動確認中..." -ForegroundColor Yellow
    
    $maxRetries = 60
    $retryCount = 0
    $healthCheckUrl = "http://localhost:8000/health"
    $backendReady = $false
    
    while ($retryCount -lt $maxRetries) {
        $retryCount++
        
        try {
            $response = Invoke-WebRequest -Uri $healthCheckUrl -UseBasicParsing -TimeoutSec 3 -ErrorAction SilentlyContinue
            
            if ($response -and $response.StatusCode -eq 200) {
                Write-Host "✓ バックエンド起動確認完了！" -ForegroundColor Green
                $backendReady = $true
                break
            }
        }
        catch {
            # エラーをスルー
        }
        
        if ($retryCount % 5 -eq 0) {
            Write-Host "  ⏳ 起動確認中... ($retryCount/$maxRetries)" -ForegroundColor Gray
        }
        Start-Sleep -Milliseconds 500
    }
    
    if (-not $backendReady) {
        Write-Host "⚠️  警告: バックエンド起動確認がタイムアウト。継続して起動します..." -ForegroundColor Yellow
        Start-Sleep -Seconds 2
    }
}
else {
    Write-Host "[2/4] ヘルスチェックをスキップ" -ForegroundColor Yellow
    Start-Sleep -Seconds 2
}

# ========================================
# フロントエンド起動
# ========================================
Write-Host ""
Write-Host "[3/4] フロントエンドを起動しています..." -ForegroundColor Yellow

$frontendDir = Join-Path -Path $projectRoot -ChildPath "front"

# フロントエンドディレクトリが存在するか確認
if (-not (Test-Path $frontendDir)) {
    Write-Host "❌ エラー: フロントエンドディレクトリが見つかりません。" -ForegroundColor Red
    Get-Job -Name "GPS-NTP-Backend" | Stop-Job
    exit 1
}

# npm モジュールが存在するか確認
$nodeModulesDir = Join-Path -Path $frontendDir -ChildPath "node_modules"
if (-not (Test-Path $nodeModulesDir)) {
    Write-Host "⚠️  警告: node_modules が見つかりません。npm install を実行してください。" -ForegroundColor Yellow
    Get-Job -Name "GPS-NTP-Backend" | Stop-Job
    exit 1
}

# ポート 5173 を使用しているプロセスを事前にキル
$frontendPort = 5173
try {
    $portPid = (netstat -ano | Select-String ":$frontendPort\s" | Select-String "LISTENING" | ForEach-Object { ($_ -split '\s+')[-1] } | Select-Object -First 1)
    if ($portPid) {
        Write-Host "  ポート $frontendPort を使用中の PID $portPid をキルします..." -ForegroundColor Gray
        Stop-Process -Id ([int]$portPid) -Force -ErrorAction SilentlyContinue
        Start-Sleep -Milliseconds 500
    }
} catch { }

# フロントエンドをバックグラウンドジョブで起動し、準備完了後にブラウザを開く
$frontendUrl = "http://localhost:$frontendPort"
$frontendJob = Start-Job -ScriptBlock {
    param($frontendDir)
    Set-Location $frontendDir
    npm run dev
} -ArgumentList $frontendDir -Name "GPS-NTP-Frontend"

Write-Host "✓ フロントエンドジョブを開始しました（ID: $($frontendJob.Id)）" -ForegroundColor Green

# ========================================
# フロントエンド起動確認 → ブラウザ自動オープン
# ========================================
Write-Host ""
Write-Host "[4/4] フロントエンドの起動確認中..." -ForegroundColor Yellow

$maxRetries = 60
$retryCount = 0
$frontendReady = $false

while ($retryCount -lt $maxRetries) {
    $retryCount++
    try {
        $resp = Invoke-WebRequest -Uri $frontendUrl -UseBasicParsing -TimeoutSec 3 -ErrorAction SilentlyContinue
        if ($resp -and $resp.StatusCode -eq 200) {
            $frontendReady = $true
            break
        }
    }
    catch { }
    if ($retryCount % 5 -eq 0) {
        Write-Host "  ⏳ 起動確認中... ($retryCount/$maxRetries)" -ForegroundColor Gray
    }
    Start-Sleep -Milliseconds 500
}

if ($frontendReady) {
    Write-Host "✓ フロントエンド起動確認完了！ブラウザを開きます..." -ForegroundColor Green
    Start-Process $frontendUrl
} else {
    Write-Host "⚠️  フロントエンド起動確認がタイムアウト。手動で $frontendUrl を開いてください。" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "===============================================" -ForegroundColor Cyan
Write-Host "✓ バックエンドとフロントエンドが起動しました！" -ForegroundColor Cyan
Write-Host "===============================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "📍 バックエンド: http://localhost:8000" -ForegroundColor Green
Write-Host "📍 フロントエンド: $frontendUrl" -ForegroundColor Green
Write-Host ""
Write-Host "終了するには Ctrl+C を押してください..." -ForegroundColor Gray
Write-Host ""

try {
    # フロントエンドジョブの出力をストリーム表示しながら待機
    while ($true) {
        $frontendJob | Receive-Job | ForEach-Object { Write-Host $_ }
        Start-Sleep -Seconds 1
    }
}
catch {
    Write-Host "❌ フロントエンド起動に失敗しました。" -ForegroundColor Red
    Write-Host $_.Exception.Message -ForegroundColor Red
}
finally {
    Write-Host ""
    Write-Host "クリーンアップ中..." -ForegroundColor Yellow
    
    # バックエンドジョブを停止
    $backendJob = Get-Job -Name "GPS-NTP-Backend" -ErrorAction SilentlyContinue
    if ($backendJob) {
        Stop-Job -Job $backendJob
        Remove-Job -Job $backendJob
        Write-Host "✓ バックエンドを停止しました。" -ForegroundColor Green
    }

    # フロントエンドジョブを停止
    $feJob = Get-Job -Name "GPS-NTP-Frontend" -ErrorAction SilentlyContinue
    if ($feJob) {
        Stop-Job -Job $feJob
        Remove-Job -Job $feJob
        Write-Host "✓ フロントエンドを停止しました。" -ForegroundColor Green
    }
}
