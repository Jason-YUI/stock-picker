"""Recommendation Tracker - Track stock recommendation win rate"""
import json
import logging
from typing import List, Dict, Optional
from datetime import datetime, timedelta
from pathlib import Path

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Record storage path
RECORD_DIR = Path(__file__).parent.parent.parent / 'data' / 'records'
RECORD_DIR.mkdir(parents=True, exist_ok=True)

# Win rate threshold
WIN_THRESHOLD = 1.0  # 1% profit = win


class RecommendationTracker:
    """Track and analyze recommendation performance"""

    def __init__(self):
        self.record_file = RECORD_DIR / 'recommendations.json'
        self._ensure_record_file()

    def _ensure_record_file(self):
        """Ensure record file exists"""
        if not self.record_file.exists():
            self._save_records({})

    def _load_records(self) -> dict:
        """Load all records"""
        try:
            with open(self.record_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to load records: {e}")
            return {}

    def _save_records(self, records: dict):
        """Save records to file"""
        try:
            with open(self.record_file, 'w', encoding='utf-8') as f:
                json.dump(records, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.error(f"Failed to save records: {e}")

    def add_recommendation(self, recommendations: List[Dict]):
        """Add today's recommendations to records"""
        today = datetime.now().strftime('%Y-%m-%d')
        records = self._load_records()

        # Store recommendations
        records[today] = {
            'date': today,
            'recommendations': recommendations,
            'status': 'pending',  # pending, completed
            'created_at': datetime.now().isoformat(),
        }

        self._save_records(records)
        logger.info(f"Added {len(recommendations)} recommendations for {today}")

    def get_today_recommendations(self) -> Optional[Dict]:
        """Get today's recommendations"""
        today = datetime.now().strftime('%Y-%m-%d')
        records = self._load_records()
        return records.get(today)

    def update_next_day_price(self, code: str, next_open: float):
        """Update next day open price for a recommendation"""
        today = datetime.now().strftime('%Y-%m-%d')
        # Get yesterday's date for the record
        yesterday = (datetime.now() - timedelta(days=1)).strftime('%Y-%m-%d')

        records = self._load_records()

        # Find the record containing this stock
        for date_key, record in records.items():
            if record.get('status') == 'pending':
                for rec in record.get('recommendations', []):
                    if rec.get('code') == code:
                        rec['next_open'] = next_open
                        rec['next_open_time'] = datetime.now().isoformat()

                        # Calculate result
                        if next_open and rec.get('price'):
                            change = ((next_open - rec['price']) / rec['price']) * 100
                            rec['actual_change'] = round(change, 2)
                            rec['result'] = 'win' if change >= WIN_THRESHOLD else 'loss'

                        logger.info(f"Updated {code} next open price: {next_open}")
                        break

        self._save_records(records)

    def mark_completed(self, date: str):
        """Mark a date's recommendations as completed"""
        records = self._load_records()
        if date in records:
            # Check if all stocks have next_open price
            all_updated = all(
                'next_open' in rec
                for rec in records[date].get('recommendations', [])
            )
            if all_updated:
                records[date]['status'] = 'completed'
                self._save_records(records)

    def get_statistics(self) -> Dict:
        """Get overall win rate statistics"""
        records = self._load_records()

        total = 0
        wins = 0
        losses = 0
        pending = 0

        win_details = []
        loss_details = []

        for date_key, record in records.items():
            if record.get('status') == 'completed':
                for rec in record.get('recommendations', []):
                    total += 1
                    result = rec.get('result')

                    if result == 'win':
                        wins += 1
                        win_details.append({
                            'date': date_key,
                            'code': rec.get('code'),
                            'name': rec.get('name'),
                            'price': rec.get('price'),
                            'next_open': rec.get('next_open'),
                            'change': rec.get('actual_change'),
                        })
                    elif result == 'loss':
                        losses += 1
                        loss_details.append({
                            'date': date_key,
                            'code': rec.get('code'),
                            'name': rec.get('name'),
                            'price': rec.get('price'),
                            'next_open': rec.get('next_open'),
                            'change': rec.get('actual_change'),
                            'reason': self._analyze_failure(rec),
                        })
            elif record.get('status') == 'pending':
                pending += len(record.get('recommendations', []))

        win_rate = (wins / total * 100) if total > 0 else 0

        return {
            'total': total,
            'wins': wins,
            'losses': losses,
            'pending': pending,
            'win_rate': round(win_rate, 1),
            'avg_gain': self._calc_avg_gain(win_details),
            'avg_loss': self._calc_avg_loss(loss_details),
            'win_details': win_details,
            'loss_details': loss_details,
        }

    def _analyze_failure(self, rec: Dict) -> str:
        """Analyze why a recommendation failed"""
        change = rec.get('actual_change', 0)
        price = rec.get('price', 0)
        change_pct = rec.get('change_pct', 0)

        reasons = []

        # High risk entry (追高)
        if change_pct > 7:
            reasons.append("追高风险")

        # Low volume (成交量不足)
        if rec.get('volume', 0) < 50000000:
            reasons.append("成交量不足")

        # Already at limit up (已涨停)
        if change_pct >= 9.5:
            reasons.append("涨停板买入风险")

        # Blue chip too stable (蓝筹股波动小)
        blue_chips = ['600519', '601318', '600036', '601398']
        if rec.get('code') in blue_chips and abs(change) < 2:
            reasons.append("蓝筹股波动小")

        # Small cap (小盘股风险)
        if rec.get('code', '').startswith('30') or rec.get('code', '').startswith('68'):
            reasons.append("小盘股波动大")

        return "，".join(reasons) if reasons else "市场因素"

    def _calc_avg_gain(self, wins: List[Dict]) -> float:
        """Calculate average gain for winning trades"""
        if not wins:
            return 0
        return round(sum(w['change'] for w in wins) / len(wins), 2)

    def _calc_avg_loss(self, losses: List[Dict]) -> float:
        """Calculate average loss for losing trades"""
        if not losses:
            return 0
        return round(sum(w['change'] for w in losses) / len(losses), 2)

    def get_pending_recommendations(self) -> List[Dict]:
        """Get all pending recommendations that need next day price update"""
        records = self._load_records()
        pending = []

        for date_key, record in records.items():
            if record.get('status') == 'pending':
                for rec in record.get('recommendations', []):
                    if 'next_open' not in rec:
                        rec['record_date'] = date_key
                        pending.append(rec)

        return pending


# Global instance
_tracker = None


def get_tracker() -> RecommendationTracker:
    """Get global tracker instance"""
    global _tracker
    if _tracker is None:
        _tracker = RecommendationTracker()
    return _tracker