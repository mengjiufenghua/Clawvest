#!/usr/bin/env bash
# Clawvest (小投虾) — 一键启动开发环境
# 初始化数据库 + 启动后端(8000) + 前端(5173)
set -e
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"

echo "=== Clawvest 小投虾 启动 ==="

# 1. Init database (idempotent: creates tables + seeds if first run)
echo "[1/3] 初始化数据库..."
python scripts/init_db.py
echo "  ✓ 数据库就绪"

# 2. Start backend on :8000
echo "[2/3] 启动后端 (FastAPI :8000)..."
python -m uvicorn api.app:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!
echo "  ✓ 后端 PID=$BACKEND_PID"

# 3. Start frontend on :5173
echo "[3/3] 启动前端 (Vite :5173)..."
cd frontend && npm run dev &
FRONTEND_PID=$!
echo "  ✓ 前端 PID=$FRONTEND_PID"

echo ""
echo "================================================"
echo "  后端:  http://localhost:8000/docs"
echo "  前端:  http://localhost:5173"
echo "  管理员: admin / 123456"
echo "  按 Ctrl+C 停止所有服务"
echo "================================================"

# Trap Ctrl+C to kill both
trap "echo '正在停止...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" INT TERM

# Wait for either to exit
wait
