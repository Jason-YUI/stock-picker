# StockPicker - 尾盘选股宝

A股短线量化选股工具，为短线交易者提供**每日收盘前的选股推荐**。

## 特性

- 📈 **智能选股**：5维度综合评分模型，精选10只股票
- 📊 **胜率追踪**：记录推荐股票，追踪次日表现，分析失败原因
- 🔄 **实时数据**：腾讯财经实时行情，支持强制刷新
- 🔔 **微信推送**：每日14:30自动推送（可选）
- ⭐ **自选股监控**：实时跟踪关注的股票
- 🔥 **板块热点**：实时热点板块排行
- 📈 **策略回测**：验证历史表现

## 交易模式

| 时间段 | 操作 |
|--------|------|
| 14:30 - 15:00 | 运行工具，获取推荐，收盘前买入 |
| 次日 09:30 - 10:00 | 早盘冲高卖出 |

## 快速开始

### 1. 克隆项目

```bash
git clone https://github.com/Jason-YUI/stock-picker.git
cd stock-picker
```

### 2. 安装依赖

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt
```

### 3. 配置微信推送（可选）

```bash
cp .env.example .env
# 编辑 .env 填入你的webhook地址
# 企业微信: WECHAT_WEBHOOK=https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxxxx
# Server酱: SERVERCHAN_SCKEY=xxxxx
```

### 4. 启动服务

```bash
# 终端1 - 后端
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000

# 终端2 - 前端
cd frontend
streamlit run app.py
```

### 5. 访问界面

- 前端：http://localhost:8501
- 后端API：http://localhost:8000
- API文档：http://localhost:8000/docs

## 选股策略

### 综合评分模型（100分制）

| 因子 | 得分范围 | 权重 | 说明 |
|------|---------|------|------|
| 涨幅得分 | 0-30分 | 30% | 涨停30分，>7%得22分 |
| 成交量得分 | 0-20分 | 20% | 成交额>5亿得20分 |
| 趋势得分 | 0-25分 | 25% | 上涨趋势加分 |
| 行业得分 | 0-15分 | 15% | 热门赛道+蓝筹股 |
| 基本面得分 | 0-10分 | 10% | 价格适中+成交活跃 |

### 策略标签

- 🏆 **涨停潜力**：涨幅>9%
- 🚀 **强势股**：涨幅3%-9%
- 🔥 **热点题材**：热门行业
- 💰 **资金活跃**：成交额大
- 📈 **趋势上涨**：稳步上涨

### 筛选条件

1. 排除ST/*ST股票
2. 排除退市股票
3. 排除跌停股票
4. 价格>0

## 胜率追踪

系统会自动记录每日推荐的股票，并在次日获取开盘价计算胜率：

- **成功标准**：次日开盘涨幅 ≥ 1%
- **失败原因分析**：追高风险、成交量不足、涨停板买入风险等

## 技术架构

```
┌──────────────────┐     ┌──────────────────┐
│  Streamlit UI   │ ←→  │   FastAPI 后端   │
│   (端口 8501)   │     │   (端口 8000)    │
└──────────────────┘     └────────┬─────────┘
                                   │
              ┌────────────────────┼────────────────────┐
              │                    │                    │
       ┌──────▼──────┐      ┌──────▼──────┐      ┌──────▼──────┐
       │  腾讯财经   │      │  数据缓存   │      │  选股引擎   │
       │ (实时行情)  │      │  (日周期)   │      │ (综合评分)  │
       └─────────────┘      └─────────────┘      └─────────────┘
```

## 目录结构

```
stock-picker/
├── backend/
│   ├── main.py                   # FastAPI入口
│   ├── api/
│   │   └── routes.py             # API路由
│   ├── services/
│   │   ├── data_fetcher.py       # 数据获取（腾讯财经）
│   │   ├── selector.py           # 选股引擎（综合评分）
│   │   ├── notifier.py           # 微信推送
│   │   ├── backtester.py         # 回测
│   │   ├── watchlist.py          # 自选股
│   │   └── recommendation_tracker.py  # 胜率追踪
│   └── models/
│       └── __init__.py
├── frontend/
│   └── app.py                    # Streamlit界面
├── data/                         # 数据存储
│   ├── cache/                    # 行情缓存
│   ├── records/                  # 推荐记录
│   └── watchlist.json            # 自选股
├── MANUAL.md                     # 使用手册
├── requirements.txt
├── start.sh
└── README.md
```

## 数据源

| 数据类型 | 来源 | 费用 |
|---------|------|------|
| 实时行情 | 腾讯财经 (qt.gtimg.cn) | 免费 |
| 股票池 | 140只行业龙头+热门概念 | - |

## API 接口

| 接口 | 说明 |
|------|------|
| GET /api/recommend | 获取今日推荐 |
| GET /api/recommend?force=true | 强制刷新推荐 |
| GET /api/sector/hot | 热点板块 |
| GET /api/watchlist | 自选股列表 |
| POST /api/watchlist | 添加自选股 |
| GET /api/tracker/statistics | 胜率统计 |
| GET /api/tracker/pending | 待验证推荐 |
| POST /api/tracker/update-price | 更新次日价格 |
| GET /api/market/summary | 市场概况 |

## 风险提示

⚠️ 所有推荐仅供参考，投资需谨慎，盈亏自负！

- 短线交易风险较高
- 请用不影响生活的资金操作
- 建议设置止损线（-5%）
- 不要盲目追高
- 单票建议仓位不超过20%

## License

MIT License