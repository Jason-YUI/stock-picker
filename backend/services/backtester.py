"""回测服务"""
import pandas as pd
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from .data_fetcher import get_fetcher

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Backtester:
    """回测引擎"""

    def __init__(self):
        self.fetcher = get_fetcher()

    def backtest_strategy(self, strategy_name: str, start_date: str, end_date: str,
                          initial_capital: float = 100000) -> Dict:
        """
        回测单个策略
        """
        logger.info(f"开始回测策略: {strategy_name}")

        # 获取历史数据日期列表
        dates = self._get_trading_dates(start_date, end_date)

        trades = []
        capital = initial_capital

        for date in dates:
            # 模拟当日选股
            # 注意：实际回测需要历史快照数据，这里简化处理
            candidates = self._get_historical_candidates(date, strategy_name)

            # 选前3只
            for stock in candidates[:3]:
                # 假设次日卖出
                exit_price = stock['price'] * (1 + stock['change_pct'] / 100)

                # 计算收益
                profit = (exit_price - stock['price']) / stock['price'] * 100
                capital *= (1 + profit / 100)

                trades.append({
                    'date': date,
                    'code': stock['code'],
                    'name': stock['name'],
                    'entry_price': stock['price'],
                    'exit_price': exit_price,
                    'profit_pct': profit,
                })

        # 计算统计指标
        total_trades = len(trades)
        winning_trades = len([t for t in trades if t['profit_pct'] > 0])
        win_rate = winning_trades / total_trades * 100 if total_trades > 0 else 0
        total_return = (capital - initial_capital) / initial_capital * 100

        avg_profit = sum([t['profit_pct'] for t in trades]) / total_trades if total_trades > 0 else 0

        return {
            'strategy': strategy_name,
            'period': f"{start_date} ~ {end_date}",
            'total_trades': total_trades,
            'winning_trades': winning_trades,
            'win_rate': round(win_rate, 2),
            'total_return': round(total_return, 2),
            'avg_profit': round(avg_profit, 2),
            'final_capital': round(capital, 2),
            'trades': trades[:10]  # 返回前10笔交易
        }

    def backtest_all_strategies(self, start_date: str, end_date: str) -> List[Dict]:
        """回测所有策略"""
        strategies = ['资金流向', '涨停回封', '趋势突破', '热点跟风']
        results = []

        for strategy in strategies:
            try:
                result = self.backtest_strategy(strategy, start_date, end_date)
                results.append(result)
            except Exception as e:
                logger.error(f"回测{strategy}失败: {e}")

        return results

    def _get_trading_dates(self, start_date: str, end_date: str) -> List[str]:
        """获取交易日列表"""
        # 简化：使用工作日
        dates = []
        start = datetime.strptime(start_date, '%Y%m%d')
        end = datetime.strptime(end_date, '%Y%m%d')

        current = start
        while current <= end:
            if current.weekday() < 5:  # 周一到周五
                dates.append(current.strftime('%Y-%m-%d'))
            current += timedelta(days=1)

        return dates[:30]  # 限制回测天数

    def _get_historical_candidates(self, date: str, strategy_name: str) -> List[Dict]:
        """获取历史候选股票（简化版）"""
        # 实际回测需要历史快照，这里用当日数据模拟
        # 返回空列表表示无法获取历史数据
        return []

    def calculate_sharpe_ratio(self, returns: List[float], risk_free_rate: float = 0.03) -> float:
        """计算夏普比率"""
        if not returns:
            return 0

        import numpy as np
        returns = np.array(returns)
        excess_returns = returns - risk_free_rate / 252

        if np.std(excess_returns) == 0:
            return 0

        return np.mean(excess_returns) / np.std(excess_returns) * np.sqrt(252)

    def calculate_max_drawdown(self, equity_curve: List[float]) -> float:
        """计算最大回撤"""
        if not equity_curve:
            return 0

        peak = equity_curve[0]
        max_dd = 0

        for value in equity_curve:
            if value > peak:
                peak = value
            dd = (peak - value) / peak
            if dd > max_dd:
                max_dd = dd

        return max_dd * 100


# 全局回测器
_backtester = None

def get_backtester() -> Backtester:
    """获取回测器单例"""
    global _backtester
    if _backtester is None:
        _backtester = Backtester()
    return _backtester