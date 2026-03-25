"""选股策略引擎 - 综合优化版"""
import logging
from typing import List, Dict, Optional
from datetime import datetime
from .data_fetcher import get_fetcher

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class Selector:
    """选股策略引擎 - 综合优化版"""

    def __init__(self):
        self.fetcher = get_fetcher()
        # 扩展股票池，获取更多候选
        self.extended_codes = self._get_extended_stock_pool()

    def _get_extended_stock_pool(self) -> List[str]:
        """获取扩展股票池 - 涵盖各行业龙头"""
        return [
            # 白酒
            '600519', '000858', '000568', '600809', '603589',
            # 银行
            '601398', '601939', '600036', '601166', '601288', '600015', '600016',
            # 保险
            '601318', '601601', '601319', '601628',
            # 券商
            '600030', '601788', '600999', '000166', '601066',
            # 房地产
            '600048', '600340', '600383', '000002', '600606',
            # 消费
            '000333', '000651', '000876', '603288', '600887',
            # 医药
            '600276', '600529', '000538', '002007', '300003', '300015',
            # 新能源车
            '002594', '300750', '002466', '002812', '601865',
            # 光伏
            '601012', '002459', '300274', '600438', '600703',
            # 半导体
            '688981', '688008', '603986', '002475', '688396',
            # AI/科技
            '300059', '002230', '300033', '688111', '000977',
            # 互联网
            '601888', '600570', '300003', '002195', '300368',
            # 军工
            '600893', '600316', '600765', '000547', '002013',
            # 有色
            '600219', '600111', '000630', '600362', '600547',
            # 化工
            '600309', '600143', '600486', '002601', '600096',
            # 基建
            '601668', '600170', '600850', '601186', '601390',
            # 电力
            '600900', '600025', '600021', '600795', '600027',
            # 交通运输
            '601006', '600026', '600029', '601111', '600115',
            # 其他热门
            '000001', '600000', '600050', '600031', '600028',
            '600009', '600104', '600690', '600176', '600588',
            '603259', '603444', '603799', '603501', '603288',
            '688041', '688126', '688185', '688223', '688317',
        ]

    def select_all_strategies(self, use_cache: bool = True) -> List[Dict]:
        """执行所有策略，返回精选股票"""
        logger.info("=" * 50)
        logger.info("Starting comprehensive stock selection...")
        logger.info("=" * 50)

        # Get real-time data (bypass cache if force refresh)
        all_stocks = self.fetcher.get_all_stocks_realtime(use_cache=use_cache)

        if not all_stocks or len(all_stocks) < 10:
            logger.warning("数据不足，使用备用候选")
            return self._get_fallback_recommendations()

        logger.info(f"获取到 {len(all_stocks)} 只股票，开始综合评分...")

        # 对每只股票进行综合评分
        scored_stocks = self._comprehensive_scoring(all_stocks)

        # 按评分排序
        scored_stocks.sort(key=lambda x: x['confidence'], reverse=True)

        # 取Top10
        recommendations = scored_stocks[:10]

        # 添加买入区间和止损
        for rec in recommendations:
            price = rec.get('price', 0)
            if price > 0:
                rec['buy_range'] = f"{price * 0.98:.2f} ~ {price * 1.02:.2f}"
                rec['stop_loss'] = round(price * 0.95, 2)
            else:
                rec['buy_range'] = '-'
                rec['stop_loss'] = '-'

        logger.info(f"选股完成，推荐 {len(recommendations)} 只股票")

        return recommendations

    def _comprehensive_scoring(self, stocks: List[Dict]) -> List[Dict]:
        """综合评分"""
        results = []

        for stock in stocks:
            # 基础过滤
            if not self._basic_filter(stock):
                continue

            # 计算各项得分
            scores = {}

            # 1. 涨幅得分 (0-30分)
            scores['change_score'] = self._calc_change_score(stock)

            # 2. 成交量得分 (0-20分)
            scores['volume_score'] = self._calc_volume_score(stock)

            # 3. 趋势得分 (0-25分)
            scores['trend_score'] = self._calc_trend_score(stock)

            # 4. 行业得分 (0-15分)
            scores['sector_score'] = self._calc_sector_score(stock)

            # 5. 基本面得分 (0-10分)
            scores['fundament_score'] = self._calc_fundament_score(stock)

            # 总分
            total_score = sum(scores.values())

            # 综合置信度
            confidence = int(total_score)

            # 生成推荐理由
            reasons = self._generate_reasons(scores, stock)

            results.append({
                'code': stock['code'],
                'name': stock['name'],
                'price': stock.get('price', 0),
                'change_pct': stock.get('change_pct', 0),
                'volume': stock.get('volume', 0),
                'turnover': stock.get('turnover', 0),
                'main_flow': stock.get('main_flow', 0),
                'strategy': self._get_strategy_label(scores),
                'reason': reasons,
                'confidence': min(95, confidence),
                # 详细得分
                'scores': scores,
            })

        return results

    def _basic_filter(self, stock: Dict) -> bool:
        """基础过滤"""
        name = stock.get('name', '')
        # 排除ST股票
        if 'ST' in name or '*ST' in name or 'S' in name:
            return False
        # 排除退市
        if '退' in name:
            return False
        # 必须有价格
        if not stock.get('price', 0):
            return False
        # 排除跌停（涨幅太负）
        if stock.get('change_pct', 0) < -9:
            return False
        return True

    def _calc_change_score(self, stock: Dict) -> float:
        """涨幅得分 (0-30分)"""
        change = stock.get('change_pct', 0)

        if change > 9.5:  # 涨停
            return 25
        elif change > 7:
            return 22
        elif change > 5:
            return 18
        elif change > 3:
            return 15
        elif change > 1:
            return 10
        elif change > 0:
            return 5
        else:
            return 0

    def _calc_volume_score(self, stock: Dict) -> float:
        """成交量得分 (0-20分)"""
        volume = stock.get('volume', 0)
        amount = stock.get('amount', 0)

        # 按成交额判断（更准确）
        if amount > 500000000:  # 5亿以上
            return 20
        elif amount > 200000000:  # 2亿以上
            return 15
        elif amount > 100000000:  # 1亿以上
            return 10
        elif amount > 50000000:  # 5000万以上
            return 5
        else:
            return 2

    def _calc_trend_score(self, stock: Dict) -> float:
        """趋势得分 (0-25分)"""
        change = stock.get('change_pct', 0)

        # 上涨趋势
        if change > 5:
            return 25
        elif change > 3:
            return 20
        elif change > 1:
            return 15
        elif change > 0:
            return 10
        # 下跌但有反弹可能
        elif change > -3:
            return 5
        else:
            return 0

    def _calc_sector_score(self, stock: Dict) -> float:
        """行业得分 (0-15分)"""
        # 热门行业加分
        name = stock.get('name', '')
        code = stock.get('code', '')

        # 热门概念
        hot_keywords = ['新能', '锂电', '光伏', 'AI', '芯片', '半导体',
                        '人工智能', '机器人', '大数据', '云计算', '医药',
                        '白酒', '新能源', '汽车', '比亚迪', '宁德']

        for keyword in hot_keywords:
            if keyword in name:
                return 15

        # 蓝筹股加分
        blue_chip_codes = ['600519', '601318', '600036', '601398',
                           '000858', '601888', '600036', '601166']

        if code in blue_chip_codes:
            return 12

        return 8

    def _calc_fundament_score(self, stock: Dict) -> float:
        """基本面得分 (0-10分)"""
        # 简化：根据价格和成交额估算
        price = stock.get('price', 0)
        amount = stock.get('amount', 0)

        # 价格适中（10-500元）给基础分
        if 10 <= price <= 500:
            base = 5
        elif price > 0:
            base = 3
        else:
            base = 0

        # 成交活跃加分
        if amount > 100000000:
            return base + 5
        elif amount > 50000000:
            return base + 3
        else:
            return base

    def _get_strategy_label(self, scores: Dict) -> str:
        """根据得分确定策略标签"""
        if scores.get('change_score', 0) >= 22:
            return '涨停潜力'
        elif scores.get('change_score', 0) >= 15:
            return '强势股'
        elif scores.get('sector_score', 0) >= 12:
            return '热点题材'
        elif scores.get('volume_score', 0) >= 15:
            return '资金活跃'
        else:
            return '趋势上涨'

    def _generate_reasons(self, scores: Dict, stock: Dict) -> str:
        """生成推荐理由"""
        reasons = []
        change = stock.get('change_pct', 0)
        amount = stock.get('amount', 0)

        # 涨幅理由
        if change > 9.5:
            reasons.append("涨停")
        elif change > 5:
            reasons.append(f"大涨{change:.1f}%")
        elif change > 3:
            reasons.append(f"强势上涨{change:.1f}%")
        elif change > 0:
            reasons.append(f"上涨{change:.1f}%")

        # 成交额理由
        if amount > 500000000:
            reasons.append("成交活跃")
        elif amount > 200000000:
            reasons.append("放量明显")

        # 行业理由
        if scores.get('sector_score', 0) >= 12:
            reasons.append("热门赛道")

        return "，".join(reasons) if reasons else "趋势向好"

    def _get_fallback_recommendations(self) -> List[Dict]:
        """备用推荐"""
        stocks = self.fetcher.get_all_stocks_realtime()

        if not stocks:
            # 返回预设的推荐
            return self._get_preset_recommendations()

        # 从现有数据中选
        candidates = []
        for stock in stocks:
            if self._basic_filter(stock):
                candidates.append({
                    'code': stock['code'],
                    'name': stock['name'],
                    'price': stock.get('price', 0),
                    'change_pct': stock.get('change_pct', 0),
                    'volume': stock.get('volume', 0),
                    'turnover': stock.get('turnover', 0),
                    'main_flow': 0,
                    'strategy': '数据参考',
                    'reason': f"实时行情，涨跌{stock.get('change_pct', 0):+.2f}%",
                    'confidence': 50,
                })

        candidates.sort(key=lambda x: x.get('change_pct', 0), reverse=True)
        return candidates[:10]

    def _get_preset_recommendations(self) -> List[Dict]:
        """预设推荐（完全无数据时）"""
        return []


_selector = None

def get_selector() -> Selector:
    global _selector
    if _selector is None:
        _selector = Selector()
    return _selector