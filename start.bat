@echo off
REM StockPicker Windows启动脚本

echo ======================================
echo   StockPicker - 尾盘选股宝
echo ======================================

REM 检查Python
python --version >nul 2>&1
if errorlevel 1 (
    echo 请先安装Python 3.9+
    pause
    exit /b 1
)

REM 创建虚拟环境
if not exist venv (
    python -m venv venv
)

REM 激活虚拟环境
call venv\Scripts\activate.bat

REM 安装依赖
pip install -r requirements.txt -q

REM 创建目录
if not exist data mkdir data
if not exist logs mkdir logs

REM 启动后端
echo 启动后端服务...
start "StockPicker Backend" cmd /k "cd backend && python -m uvicorn main:app --host 0.0.0.0 --port 8000"

timeout /t 3 /nobreak >nul

REM 启动前端
echo 启动前端界面...
start "StockPicker Frontend" cmd /k "cd frontend && streamlit run app.py --server.port 8501"

echo ======================================
echo   服务启动完成!
echo ======================================
echo 后端API: http://localhost:8000
echo 前端界面: http://localhost:8501
echo.
echo 按任意键打开浏览器
pause >nul

start http://localhost:8501