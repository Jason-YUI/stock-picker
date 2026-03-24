"""自选股管理服务"""
import json
import logging
from typing import List, Dict, Optional
from pathlib import Path
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WatchlistManager:
    """自选股管理器"""

    def __init__(self, data_dir: str = None):
        if data_dir is None:
            data_dir = Path(__file__).parent.parent.parent / 'data'
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(exist_ok=True)
        self.file_path = self.data_dir / 'watchlist.json'

    def get_watchlist(self) -> List[Dict]:
        """获取自选股列表"""
        if not self.file_path.exists():
            return []

        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"读取自选股失败: {e}")
            return []

    def add_stock(self, code: str, name: str, target_price: float = None,
                  alert_pct: float = None) -> bool:
        """添加自选股"""
        watchlist = self.get_watchlist()

        # 检查是否已存在
        for stock in watchlist:
            if stock['code'] == code:
                return False

        watchlist.append({
            'code': code,
            'name': name,
            'target_price': target_price,
            'alert_pct': alert_pct,
            'add_time': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        })

        return self._save_watchlist(watchlist)

    def remove_stock(self, code: str) -> bool:
        """删除自选股"""
        watchlist = self.get_watchlist()
        watchlist = [s for s in watchlist if s['code'] != code]
        return self._save_watchlist(watchlist)

    def update_stock(self, code: str, **kwargs) -> bool:
        """更新自选股信息"""
        watchlist = self.get_watchlist()

        for stock in watchlist:
            if stock['code'] == code:
                stock.update(kwargs)
                return self._save_watchlist(watchlist)

        return False

    def _save_watchlist(self, watchlist: List[Dict]) -> bool:
        """保存自选股列表"""
        try:
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(watchlist, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            logger.error(f"保存自选股失败: {e}")
            return False


# 全局管理器
_watchlist_manager = None

def get_watchlist_manager() -> WatchlistManager:
    """获取自选股管理器"""
    global _watchlist_manager
    if _watchlist_manager is None:
        _watchlist_manager = WatchlistManager()
    return _watchlist_manager