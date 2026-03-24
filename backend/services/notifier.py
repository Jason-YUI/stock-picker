"""通知服务 - 微信推送"""
import requests
import logging
from typing import List, Dict, Optional
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WechatNotifier:
    """微信推送服务"""

    def __init__(self, webhook_url: str = None):
        """
        初始化微信推送
        支持两种方式:
        1. 企业微信webhook
        2. 微信server酱推送
        """
        self.webhook_url = webhook_url or ""
        self.serverchan_url = "https://sctapi.ftqq.com/{sckey}.send"

    def set_webhook(self, url: str):
        """设置企业微信webhook地址"""
        self.webhook_url = url

    def set_serverchan(self, sckey: str):
        """设置Server酱sckey"""
        self.serverchan_url = self.serverchan_url.format(sckey=sckey)

    def send_recommendations(self, stocks: List[Dict], date: str = None) -> bool:
        """发送每日推荐"""
        if not date:
            date = datetime.now().strftime('%Y-%m-%d')

        # 格式化消息
        message = self._format_message(stocks, date)

        # 尝试多种推送方式
        if self.webhook_url:
            if self._send_webhook(message):
                return True

        if 'sctapi.ftqq.com' in self.serverchan_url and 'sckey' not in self.serverchan_url:
            logger.warning("Server酱未配置sckey，跳过微信推送")
            return False

        return False

    def _format_message(self, stocks: List[Dict], date: str) -> str:
        """格式化推送消息"""
        lines = [
            f"📈 **每日股票推荐** - {date}",
            "",
            f"共推荐 **{len(stocks)}** 只股票",
            ""
        ]

        for i, stock in enumerate(stocks, 1):
            code = stock['code']
            name = stock['name']
            price = stock.get('price', 0)
            change = stock.get('change_pct', 0)
            reason = stock.get('reason', '')
            strategy = stock.get('strategy', '')
            confidence = stock.get('confidence', 0)

            # 计算买入区间和止损
            buy_range = f"{price * 0.98:.2f} - {price * 1.02:.2f}" if price else "—"

            lines.append(f"**{i}. {code} {name}**")
            lines.append(f"   价格: {price:.2f} ({change:+.2f}%)")
            lines.append(f"   买入: {buy_range}")
            lines.append(f"   策略: {strategy} | 置信度: {confidence}%")
            lines.append(f"   理由: {reason}")
            lines.append("")

        lines.extend([
            "---",
            "⚠️ 风险提示：所有推荐仅供参考，投资需谨慎",
            "🔧 自动生成于 StockPicker"
        ])

        return "\n".join(lines)

    def _send_webhook(self, message: str) -> bool:
        """发送企业微信webhook"""
        if not self.webhook_url:
            return False

        try:
            data = {
                "msgtype": "markdown",
                "markdown": {
                    "content": message
                }
            }

            response = requests.post(self.webhook_url, json=data, timeout=10)

            if response.status_code == 200:
                logger.info("微信推送成功")
                return True
            else:
                logger.error(f"微信推送失败: {response.status_code}")
                return False

        except Exception as e:
            logger.error(f"微信推送异常: {e}")
            return False

    def send_serverchan(self, message: str, title: str = "股票推荐") -> bool:
        """发送Server酱推送"""
        try:
            # 从URL中提取sckey
            if '{sckey}' in self.serverchan_url:
                logger.warning("Server酱sckey未配置")
                return False

            data = {
                "title": title,
                "content": message
            }

            response = requests.post(self.serverchan_url, data=data, timeout=10)

            if response.status_code == 200:
                result = response.json()
                if result.get('code') == 0:
                    logger.info("Server酱推送成功")
                    return True

            logger.error(f"Server酱推送失败: {response.text}")
            return False

        except Exception as e:
            logger.error(f"Server酱推送异常: {e}")
            return False

    def send_alert(self, message: str, title: str = "股票提醒") -> bool:
        """发送提醒消息"""
        if self.webhook_url:
            full_message = f"**{title}**\n\n{message}"
            return self._send_webhook(full_message)
        return False


# 全局通知器
_notifier = None

def get_notifier(webhook_url: str = None, sckey: str = None) -> WechatNotifier:
    """获取通知器单例"""
    global _notifier
    if _notifier is None:
        _notifier = WechatNotifier()
    if webhook_url:
        _notifier.set_webhook(webhook_url)
    if sckey:
        _notifier.set_serverchan(sckey)
    return _notifier