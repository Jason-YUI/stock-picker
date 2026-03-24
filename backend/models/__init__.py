"""股票推荐模型"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


class StockRecommendation(BaseModel):
    """股票推荐"""
    code: str                    # 股票代码
    name: str                    # 股票名称
    price: float                 # 当前价格
    change_pct: float            # 涨跌幅
    reason: str                  # 推荐理由
    strategy: str                 # 策略名称
    buy_range: str               # 买入区间
    stop_loss: float             # 止损价
    volume: int                  # 成交量
    turnover: float              # 换手率
    main_flow: float             # 主力净流入
    market_cap: float            # 流通市值
    confidence: float             # 推荐置信度 0-100


class SectorHot(BaseModel):
    """热点板块"""
    name: str                    # 板块名称
    change_pct: float            # 板块涨幅
    limit_count: int             # 涨停家数
    stocks: List[str]            # 板块内股票


class DailyReport(BaseModel):
    """每日报告"""
    date: str                    # 日期
    recommendations: List[StockRecommendation]  # 推荐股票
    sector_hots: List[SectorHot] # 热点板块
    total_count: int             # 推荐数量


class SelfStock(BaseModel):
    """自选股"""
    code: str
    name: str
    add_time: str
    target_price: Optional[float] = None
    alert_pct: Optional[float] = None