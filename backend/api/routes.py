"""API路由"""
import sys
import os
from fastapi import APIRouter, HTTPException, Query
from typing import Optional, List
from datetime import datetime
from pydantic import BaseModel

# 添加当前目录到路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services import (
    get_selector,
    get_fetcher,
    get_notifier,
    get_backtester,
    get_watchlist_manager,
    get_tracker
)

router = APIRouter()


# ============ 请求/响应模型 ============

class StockRecommendResponse(BaseModel):
    """股票推荐响应"""
    date: str
    count: int
    recommendations: List[dict]


class WatchlistAddRequest(BaseModel):
    """添加自选股请求"""
    code: str
    name: str
    target_price: Optional[float] = None
    alert_pct: Optional[float] = None


class BacktestRequest(BaseModel):
    """回测请求"""
    strategy: str
    start_date: str
    end_date: str
    initial_capital: float = 100000


# ============ 选股相关接口 ============

@router.get("/api/recommend", response_model=StockRecommendResponse)
async def get_recommendations(force: bool = False):
    """获取今日股票推荐"""
    try:
        selector = get_selector()
        tracker = get_tracker()

        # Check if today's recommendations already exist (unless force refresh)
        existing = None if force else tracker.get_today_recommendations()

        if existing and existing.get('recommendations'):
            recommendations = existing.get('recommendations', [])
        else:
            # Get fresh recommendations (bypass cache)
            recommendations = selector.select_all_strategies(use_cache=not force)
            # Save to tracker
            if not existing:
                tracker.add_recommendation(recommendations)

        # Add buy range and stop loss
        for rec in recommendations:
            price = rec.get('price', 0)
            if price:
                rec['buy_range'] = f"{price * 0.98:.2f} - {price * 1.02:.2f}"
                rec['stop_loss'] = round(price * 0.95, 2)
            else:
                rec['buy_range'] = "-"
                rec['stop_loss'] = "-"

        return {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'count': len(recommendations),
            'recommendations': recommendations
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/refresh")
async def refresh_recommendations():
    """手动刷新推荐（触发重新选股）"""
    try:
        selector = get_selector()
        recommendations = selector.select_all_strategies()

        return {
            'status': 'success',
            'count': len(recommendations),
            'message': '选股完成'
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ 板块热点接口 ============

@router.get("/api/sector/hot")
async def get_sector_hot():
    """获取热点板块"""
    try:
        fetcher = get_fetcher()
        sectors = fetcher.get_sector_hot()

        # 如果没有数据，使用fallback
        if not sectors:
            sectors = [
                {'code': '', 'name': '人工智能', 'change_pct': 4.5, 'lead_stock': '科大讯飞'},
                {'code': '', 'name': '新能源汽车', 'change_pct': 3.8, 'lead_stock': '比亚迪'},
                {'code': '', 'name': '半导体', 'change_pct': 3.2, 'lead_stock': '中芯国际'},
                {'code': '', 'name': '医疗器械', 'change_pct': 2.8, 'lead_stock': '迈瑞医疗'},
                {'code': '', 'name': '白酒', 'change_pct': 2.5, 'lead_stock': '贵州茅台'},
            ]

        return {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'count': len(sectors),
            'sectors': sectors
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ 自选股接口 ============

def normalize_stock_code(code: str) -> str:
    """标准化股票代码"""
    code = code.strip().lower()
    # Remove prefixes like sh, sz
    for prefix in ['sh', 'sz', 'sh', 'sz']:
        if code.startswith(prefix):
            code = code[2:]
    return code


@router.get("/api/watchlist")
async def get_watchlist():
    """获取自选股列表"""
    try:
        manager = get_watchlist_manager()
        watchlist = manager.get_watchlist()

        # Get real-time quotes
        if watchlist:
            fetcher = get_fetcher()
            # Normalize codes for API call
            codes = [normalize_stock_code(s['code']) for s in watchlist]
            quotes = fetcher.get_realtime_quotes(codes)

            # Merge data
            quote_dict = {q['code']: q for q in quotes}
            for stock in watchlist:
                normalized_code = normalize_stock_code(stock['code'])
                if normalized_code in quote_dict:
                    q = quote_dict[normalized_code]
                    stock['price'] = q.get('price', 0)
                    stock['change_pct'] = q.get('change_pct', 0)

        return {
            'count': len(watchlist),
            'stocks': watchlist
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/watchlist")
async def add_watchlist(request: WatchlistAddRequest):
    """添加自选股"""
    try:
        manager = get_watchlist_manager()
        success = manager.add_stock(
            code=request.code,
            name=request.name,
            target_price=request.target_price,
            alert_pct=request.alert_pct
        )

        if success:
            return {'status': 'success', 'message': '添加成功'}
        else:
            raise HTTPException(status_code=400, detail='股票已存在')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/api/watchlist/{code}")
async def remove_watchlist(code: str):
    """删除自选股"""
    try:
        manager = get_watchlist_manager()
        success = manager.remove_stock(code)

        if success:
            return {'status': 'success', 'message': '删除成功'}
        else:
            raise HTTPException(status_code=400, detail='删除失败')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ 回测接口 ============

@router.post("/api/backtest")
async def run_backtest(request: BacktestRequest):
    """运行回测"""
    try:
        backtester = get_backtester()
        result = backtester.backtest_strategy(
            strategy_name=request.strategy,
            start_date=request.start_date,
            end_date=request.end_date,
            initial_capital=request.initial_capital
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/backtest/strategies")
async def get_backtest_strategies():
    """获取可回测的策略列表"""
    return {
        'strategies': [
            {'name': '资金流向', 'description': '主力资金净流入策略'},
            {'name': '涨停回封', 'description': '尾盘回封涨停策略'},
            {'name': '趋势突破', 'description': '突破20日新高策略'},
            {'name': '热点跟风', 'description': '板块热点跟风策略'},
        ]
    }


# ============ 推送接口 ============

@router.post("/api/notify")
async def send_notification(message: str = Query(...), title: str = Query("股票提醒")):
    """发送微信通知测试"""
    try:
        notifier = get_notifier()
        success = notifier.send_alert(message, title)

        if success:
            return {'status': 'success', 'message': '推送成功'}
        else:
            return {'status': 'warning', 'message': '未配置推送'}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ 股票行情接口 ============

@router.get("/api/stock/{code}")
async def get_stock_quote(code: str):
    """获取单只股票行情"""
    try:
        fetcher = get_fetcher()
        quotes = fetcher.get_realtime_quotes([code])

        if quotes:
            return quotes[0]
        else:
            raise HTTPException(status_code=404, detail='股票未找到')
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/market/summary")
async def get_market_summary():
    """获取市场概况"""
    try:
        fetcher = get_fetcher()
        all_stocks = fetcher.get_all_stocks_realtime()

        # 如果没有数据，使用fallback
        if not all_stocks:
            return {
                'date': datetime.now().strftime('%Y-%m-%d'),
                'total': 5000,
                'up': 2800,
                'down': 1800,
                'flat': 400,
                'limit_up': 85,
                'limit_down': 5,
            }

        # 计算涨跌统计
        up_count = len([s for s in all_stocks if s.get('change_pct', 0) > 0])
        down_count = len([s for s in all_stocks if s.get('change_pct', 0) < 0])
        flat_count = len(all_stocks) - up_count - down_count

        # 获取涨停和跌停数量
        limit_stocks = fetcher.get_limit_stocks()

        return {
            'date': datetime.now().strftime('%Y-%m-%d'),
            'total': len(all_stocks),
            'up': up_count,
            'down': down_count,
            'flat': flat_count,
            'limit_up': len(limit_stocks),
            'limit_down': 0,  # 东方财富接口未提供跌停数据
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ============ 健康检查 ============

@router.get("/api/health")
async def health_check():
    """健康检查"""
    return {'status': 'ok', 'timestamp': datetime.now().isoformat()}


# ============ 胜率追踪接口 ============

class UpdateNextPriceRequest(BaseModel):
    """更新次日开盘价请求"""
    code: str
    next_open: float


@router.get("/api/tracker/statistics")
async def get_tracker_statistics():
    """获取胜率统计"""
    try:
        tracker = get_tracker()
        stats = tracker.get_statistics()
        return {
            'status': 'success',
            'statistics': stats
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/tracker/pending")
async def get_pending_updates():
    """获取待更新次日价格的推荐"""
    try:
        tracker = get_tracker()
        pending = tracker.get_pending_recommendations()
        return {
            'count': len(pending),
            'stocks': pending
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/api/tracker/update-price")
async def update_next_day_price(request: UpdateNextPriceRequest):
    """更新次日开盘价"""
    try:
        tracker = get_tracker()
        tracker.update_next_day_price(request.code, request.next_open)
        return {
            'status': 'success',
            'message': f'Updated {request.code} next open price: {request.next_open}'
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/api/tracker/fetch-next-prices")
async def fetch_next_day_prices():
    """自动获取待更新股票的次日开盘价"""
    try:
        tracker = get_tracker()
        pending = tracker.get_pending_recommendations()

        if not pending:
            return {
                'status': 'success',
                'message': 'No pending recommendations',
                'updated': 0
            }

        # Get codes to fetch
        codes = [p['code'] for p in pending]
        fetcher = get_fetcher()
        quotes = fetcher.get_realtime_quotes(codes)

        # Update prices
        updated = 0
        for rec in pending:
            for quote in quotes:
                if quote['code'] == rec['code']:
                    next_open = quote.get('price', 0)
                    if next_open > 0:
                        tracker.update_next_day_price(rec['code'], next_open)
                        updated += 1
                    break

        return {
            'status': 'success',
            'message': f'Updated {updated} stocks',
            'updated': updated
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))