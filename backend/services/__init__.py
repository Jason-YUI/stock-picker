"""服务模块"""
from .data_fetcher import get_fetcher
from .selector import get_selector
from .notifier import get_notifier
from .backtester import get_backtester
from .watchlist import get_watchlist_manager
from .recommendation_tracker import get_tracker

__all__ = [
    'get_fetcher',
    'get_selector',
    'get_notifier',
    'get_backtester',
    'get_watchlist_manager',
    'get_tracker',
]