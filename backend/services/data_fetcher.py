"""数据获取服务 - 使用腾讯财经接口"""
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry
import pandas as pd
from typing import List, Dict, Optional
from datetime import datetime
import json
import logging
import warnings
import os
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
warnings.filterwarnings('ignore')

# 完全禁用代理
os.environ['NO_PROXY'] = '*'
os.environ['no_proxy'] = '*'
for key in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
    if key in os.environ:
        del os.environ[key]

# 缓存目录
CACHE_DIR = Path(__file__).parent.parent.parent / 'data' / 'cache'
CACHE_DIR.mkdir(parents=True, exist_ok=True)


def create_session() -> requests.Session:
    """创建一个不使用代理的session"""
    session = requests.Session()
    session.trust_env = False

    retry = Retry(total=3, backoff_factor=1, status_forcelist=[500, 502, 503, 504])
    adapter = HTTPAdapter(max_retries=retry)
    session.mount('http://', adapter)
    session.mount('https://', adapter)

    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    })

    return session


def parse_tencent_stock(data: str) -> Optional[Dict]:
    """Parse Tencent Finance stock data"""
    try:
        # Format: v_sh600519="field1~field2~..."
        data = data.strip()
        if not data or '=' not in data:
            return None

        parts = data.split('=')
        if len(parts) < 2:
            return None

        code_with_prefix = parts[0].replace('v_', '').strip()
        code = code_with_prefix[2:] if code_with_prefix.startswith('sh') or code_with_prefix.startswith('sz') else code_with_prefix

        fields = parts[1].strip('"').split('~')
        if len(fields) < 10:
            return None

        return {
            'code': code,
            'name': fields[1],  # Stock name
            'price': float(fields[3]) if fields[3] else 0,  # Current price
            'open': float(fields[5]) if fields[5] else 0,  # Open price
            'high': float(fields[6]) if fields[6] else 0,  # High price
            'low': float(fields[7]) if fields[7] else 0,  # Low price
            'volume': int(fields[8]) if fields[8] else 0,  # Volume
            'amount': float(fields[9]) if fields[9] else 0,  # Amount
            'change_pct': float(fields[31]) if len(fields) > 31 and fields[31] else 0,  # Change %
        }
    except Exception as e:
        return None


class DataFetcher:
    """数据获取器 - 使用腾讯财经"""

    def __init__(self):
        self.session = create_session()
        # 扩展股票池 - 涵盖各行业龙头和热门股票
        self.priority_codes = [
            # 白酒龙头
            '600519', '000858', '000568', '600809', '603589',
            # 银行
            '601398', '601939', '600036', '601166', '601288', '600015', '600016',
            '000001', '600000', '600015', '600016', '600018', '600036',
            # 保险
            '601318', '601601', '601319', '601628',
            # 券商
            '600030', '601788', '600999', '000166', '601066', '601788',
            # 消费
            '000333', '000651', '000876', '603288', '600887', '000596',
            # 医药龙头
            '600276', '600529', '000538', '002007', '300003', '300015',
            '000566', '000513', '002294', '603939', '603858',
            # 新能源车
            '002594', '300750', '002466', '002812', '601865', '600418',
            # 光伏
            '601012', '002459', '300274', '600438', '600703', '002610',
            # 半导体
            '688981', '688008', '603986', '002475', '688396', '688126',
            '688041', '688185', '688223', '688317', '688111',
            # AI/科技
            '300059', '002230', '300033', '000977', '002410',
            '300033', '300454', '300498', '688111', '688228',
            # 互联网
            '601888', '600570', '002195', '300368', '002555',
            # 军工
            '600893', '600316', '600765', '000547', '002013', '600038',
            # 有色
            '600219', '600111', '000630', '600362', '600547', '000807',
            # 化工
            '600309', '600143', '600486', '002601', '600096', '600423',
            # 基建
            '601668', '600170', '600850', '601186', '601390', '601800',
            # 电力
            '600900', '600025', '600021', '600795', '600027', '600795',
            # 交通运输
            '601006', '600026', '600029', '601111', '600115', '600115',
            # 地产
            '600048', '600340', '600383', '000002', '600606', '600266',
            # 家电
            '000333', '000651', '000404', '603868', '000921',
            # 其他热门
            '600050', '600031', '600028', '600009', '600104', '600690',
            '600176', '600588', '603259', '603444', '603799', '603501',
            '688041', '688126', '688185', '688223', '688317',
            # 创业板热门
            '300750', '300059', '300033', '300003', '300015', '300122',
            '300124', '300142', '300166', '300212', '300274', '300347',
            # 科创板
            '688981', '688008', '688126', '688041', '688185', '688223',
            '688317', '688111', '688396', '688228', '688327', '688399',
        ]
        # 去重
        self.priority_codes = list(set(self.priority_codes))

    def _get_cache(self, key: str) -> Optional[dict]:
        """读取缓存"""
        cache_file = CACHE_DIR / f"{key}_{datetime.now().strftime('%Y%m%d')}.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except:
                pass
        return None

    def _set_cache(self, key: str, data: dict):
        """设置缓存"""
        cache_file = CACHE_DIR / f"{key}_{datetime.now().strftime('%Y%m%d')}.json"
        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False)
        except:
            pass

    def get_realtime_quotes(self, codes: List[str]) -> List[Dict]:
        """获取实时行情 - 腾讯财经接口"""
        if not codes:
            return []

        # 准备腾讯财经格式的代码
        stock_list = []
        for c in codes:
            if c.startswith('6'):
                stock_list.append(f"sh{c}")
            elif c.startswith(('0', '3')):
                stock_list.append(f"sz{c}")

        url = f"http://qt.gtimg.cn/q={','.join(stock_list)}"

        try:
            response = self.session.get(url, timeout=15)
            results = []

            for line in response.text.split(';'):
                if line.strip():
                    stock = parse_tencent_stock(line)
                    if stock:
                        results.append(stock)

            return results
        except Exception as e:
            logger.error(f"获取实时行情失败: {e}")
            return []

    def get_all_stocks_realtime(self, use_cache: bool = True) -> List[Dict]:
        """获取所有股票实时行情 - 使用腾讯财经"""
        # Try to read cache unless explicitly disabled
        if use_cache:
            cache_data = self._get_cache('all_stocks')
            if cache_data:
                logger.info("Using cached data")
                return cache_data

        # Use Tencent Finance to get priority stocks
        results = self.get_realtime_quotes(self.priority_codes)

        if results:
            self._set_cache('all_stocks', results)
            logger.info(f"Retrieved {len(results)} stocks via Tencent Finance")

        return results

    def get_capital_flow(self) -> List[Dict]:
        """获取资金流向 - 使用优先股票"""
        cache_data = self._get_cache('capital_flow')
        if cache_data:
            return cache_data

        # 获取实时数据作为资金流向参考
        stocks = self.get_all_stocks_realtime()
        if stocks:
            # 按涨跌幅排序作为资金流向的近似
            stocks_sorted = sorted(stocks, key=lambda x: x.get('change_pct', 0), reverse=True)
            for i, s in enumerate(stocks_sorted):
                s['main_flow'] = (50 - i) * 1000  # 模拟资金流向
            self._set_cache('capital_flow', stocks_sorted)
            return stocks_sorted

        return []

    def get_limit_stocks(self) -> List[Dict]:
        """获取涨停股票 - 通过涨跌幅判断"""
        stocks = self.get_all_stocks_realtime()
        if not stocks:
            return []

        # 找出涨停的股票（涨跌幅 >= 9.9%）
        limit_stocks = []
        for s in stocks:
            change_pct = s.get('change_pct', 0)
            if change_pct >= 9.5:  # 接近涨停
                limit_stocks.append({
                    'code': s['code'],
                    'name': s['name'],
                    'price': s['price'],
                    'change_pct': change_pct,
                    'volume': s.get('volume', 0),
                    'turnover': 0,
                    'time': '',
                    'first_time': '',
                    'last_time': '',
                })

        return sorted(limit_stocks, key=lambda x: x['change_pct'], reverse=True)

    def get_sector_hot(self) -> List[Dict]:
        """获取热点板块 - 使用涨跌幅排序的热门股票作为热点参考"""
        try:
            # Get real-time data
            stocks = self.get_all_stocks_realtime(use_cache=False)

            if not stocks:
                # Fallback to index data if no stock data
                return self._get_index_data()

            # Sort by change_pct to find hot stocks
            sorted_stocks = sorted(stocks, key=lambda x: x.get('change_pct', 0), reverse=True)

            # Get top gainers as "hot stocks"
            results = []
            seen_sectors = set()

            for s in sorted_stocks[:20]:
                name = s.get('name', '')
                change = s.get('change_pct', 0)

                if change <= 0:
                    break

                # Map to common sectors based on stock name/industry
                sector = self._guess_sector(s.get('code', ''), name)

                if sector not in seen_sectors:
                    seen_sectors.add(sector)
                    results.append({
                        'code': s.get('code', ''),
                        'name': sector,
                        'change_pct': change,
                        'lead_stock': name,
                    })

                if len(results) >= 5:
                    break

            # If we don't have enough sectors, add index data
            if len(results) < 5:
                index_data = self._get_index_data()
                results.extend(index_data[:5-len(results)])

            return results

        except Exception as e:
            logger.warning(f"获取板块失败: {e}")
            return self._get_index_data()

    def _get_index_data(self) -> List[Dict]:
        """获取大盘指数数据"""
        try:
            url = "http://qt.gtimg.cn/q=s_sh000001,s_sz399001"
            response = self.session.get(url, timeout=10)

            results = []
            for line in response.text.split(';'):
                if 's_sh000001' in line:
                    data = line.split('=')[1].strip('"').split('~')
                    if len(data) > 1:
                        results.append({
                            'code': 'sh000001',
                            'name': '上证指数',
                            'change_pct': float(data[31]) if len(data) > 31 and data[31] else 0,
                            'lead_stock': '',
                        })
                elif 's_sz399001' in line:
                    data = line.split('=')[1].strip('"').split('~')
                    if len(data) > 1:
                        results.append({
                            'code': 'sz399001',
                            'name': '深证成指',
                            'change_pct': float(data[31]) if len(data) > 31 and data[31] else 0,
                            'lead_stock': '',
                        })

            return results
        except Exception as e:
            logger.warning(f"获取指数失败: {e}")
            return []

    def _guess_sector(self, code: str, name: str) -> str:
        """Guess sector based on stock code and name"""
        # Common sector mappings
        sector_keywords = {
            '新能源': ['宁德', '比亚迪', '光伏', '锂电', '新能', '储能'],
            '人工智能': ['AI', '智能', '芯片', '半导体', '科大'],
            '医药': ['医药', '医疗', '药', '康', '健'],
            '白酒': ['茅台', '五粮液', '泸州', '洋河', '汾酒'],
            '银行': ['银行', '工行', '建行', '农行', '招行'],
            '保险': ['保险', '平安', '人寿', '太保'],
            '券商': ['证券', '券商', '华泰', '中信'],
            '汽车': ['汽车', '比亚迪', '长安', '长城'],
            '地产': ['地产', '万科', '保利', '华侨城'],
            '基建': ['建筑', '基建', '工程', '中铁', '中建'],
            '电力': ['电力', '电网', '三峡', '水电'],
            '军工': ['军工', '航发', '中航', '航天'],
            '消费': ['消费', '家电', '格力', '美的', '海尔'],
        }

        for sector, keywords in sector_keywords.items():
            for kw in keywords:
                if kw in name:
                    return sector

        # Default sector based on code
        if code.startswith('600') or code.startswith('601'):
            return '主板'
        elif code.startswith('000'):
            return '深市主板'
        elif code.startswith('300'):
            return '创业板'
        elif code.startswith('68'):
            return '科创板'

        return '热门股'

    def get_daily_kline(self, code: str, days: int = 30) -> pd.DataFrame:
        """获取日K线"""
        return pd.DataFrame()

    def get_market_cap(self, code: str) -> float:
        """获取流通市值"""
        return 0


# 全局数据获取器实例
_fetcher = None

def get_fetcher() -> DataFetcher:
    global _fetcher
    if _fetcher is None:
        _fetcher = DataFetcher()
    return _fetcher