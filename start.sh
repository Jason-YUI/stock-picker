#!/bin/bash

# StockPicker 启动脚本

# 颜色定义
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo -e "${GREEN}======================================${NC}"
echo -e "${GREEN}  StockPicker - 尾盘选股宝${NC}"
echo -e "${GREEN}======================================${NC}"

# 检查Python环境
if ! command -v python3 &> /dev/null; then
    echo -e "${YELLOW}请先安装Python 3.9+${NC}"
    exit 1
fi

# 创建虚拟环境（如果不存在）
if [ ! -d "venv" ]; then
    echo -e "${YELLOW}创建虚拟环境...${NC}"
    python3 -m venv venv
fi

# 激活虚拟环境
source venv/bin/activate

# 安装依赖
echo -e "${YELLOW}安装依赖...${NC}"
pip install -r requirements.txt -q

# 创建数据目录
mkdir -p data logs

# 启动后端
echo -e "${GREEN}启动后端服务...${NC}"
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

echo -e "${GREEN}后端已启动 (PID: $BACKEND_PID)${NC}"

# 等待后端启动
sleep 3

# 启动前端
echo -e "${GREEN}启动前端界面...${NC}"
cd ../frontend
streamlit run app.py --server.port 8501 --server.address localhost &
FRONTEND_PID=$!

echo -e "${GREEN}前端已启动 (PID: $FRONTEND_PID)${NC}"

echo ""
echo -e "${GREEN}======================================${NC}"
echo -e "${GREEN}  服务启动完成!${NC}"
echo -e "${GREEN}======================================${NC}"
echo "后端API: http://localhost:8000"
echo "前端界面: http://localhost:8501"
echo "API文档: http://localhost:8000/docs"
echo ""
echo -e "按 ${YELLOW}Ctrl+C${NC} 停止服务"
echo ""

# 等待用户中断
trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM

wait