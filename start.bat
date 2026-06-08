@echo off
chcp 65001 >nul
title 小投虾 Clawvest

echo.
echo   🦞 小投虾 Clawvest 启动中...
echo   ================================
echo.

cd /d "%~dp0"

REM Check conda
where conda >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo   [ERROR] 未找到 conda，请先安装 Anaconda/Miniconda
    pause
    exit /b 1
)

REM Activate conda env
call conda activate xiaotouxia 2>nul
if %ERRORLEVEL% NEQ 0 (
    echo   [WARN] conda activate failed, trying conda run...
)

REM Init database if needed
if not exist "data\clawvest.db" (
    echo   [DB] 初始化数据库...
    python scripts\init_db.py
)

echo   [Backend]  http://localhost:8000
echo   [Frontend] http://localhost:5173
echo   [Swagger]  http://localhost:8000/docs
echo.
echo   按 Ctrl+C 停止所有服务
echo   ================================
echo.

python scripts\run_dev.py
pause
