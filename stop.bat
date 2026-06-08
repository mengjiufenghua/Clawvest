@echo off
chcp 65001 >nul
echo 🛑 停止小投虾所有服务...
taskkill /F /IM python.exe >nul 2>&1
taskkill /F /IM node.exe >nul 2>&1
echo ✅ 已停止
