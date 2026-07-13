import asyncpg
import logging
from datetime import datetime
from collections import defaultdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class MomentumAgent:
    def __init__(self, db_pool):
        self.db_pool = db_pool

    async def analyze_token(self, token_id, token_mint):
        try:
            txns = await self._get_recent(token_id)
            if len(txns) < 5:
                return self._default("Not enough txns")
            vol = self._volume_velocity(txns)
            accel = self._buyer_acceleration(txns)
            bot, organic = self._bot_detection(txns)
            score = self._score(vol, accel, bot, organic)
            conf = self._confidence(txns)
            return {
                'token_id': token_id,
                'volume_velocity_5s': vol['5s'],
                'volume_velocity_30s': vol['30s'],
                'volume_velocity_5m': vol['5m'],
                'buyer_acceleration': accel,
                'bot_activity_score': bot,
                'organic_confidence': organic,
                'momentum_score': score,
                'confidence_interval': conf
            }
        except Exception as e:
            logger.error(f"Momentum error: {e}")
            return self._default(str(e))

    async def _get_recent(self, token_id):
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT wallet, amount, is_buy, timestamp
                FROM transactions
                WHERE token_id = $1 AND timestamp > NOW() - INTERVAL '5 minutes'
                ORDER BY timestamp ASC
            """, token_id)
        return [dict(r) for r in rows]

    def _volume_velocity(self, txns):
        now = datetime.now()
        v5 = sum(t['amount'] for t in txns if (now - t['timestamp']).total_seconds() <= 5)
        v30 = sum(t['amount'] for t in txns if (now - t['timestamp']).total_seconds() <= 30)
        v5m = sum(t['amount'] for t in txns)
        return {'5s': v5/5 if v5>0 else 0, '30s': v30/30 if v30>0 else 0, '5m': v5m/300 if v5m>0 else 0}

    def _buyer_acceleration(self, txns):
        if len(txns) < 2:
            return 0.0
        buyers = defaultdict(int)
        for t in txns:
            if t['is_buy']:
                sec = t['timestamp'].strftime('%Y-%m-%d %H:%M:%S')
                buyers[sec] += 1
        if len(buyers) < 2:
            return 0.0
        sorted_t = sorted(buyers.items())
        last10 = sum(c for _, c in sorted_t[-10:])
        prev10 = sum(c for _, c in sorted_t[-20:-10])
        if prev10 == 0:
            return last10/10 if last10>0 else 0.0
        return max(0.0, (last10 - prev10) / prev10)

    def _bot_detection(self, txns):
        if len(txns) < 10:
            return 0.0, 0.0
        wallets = {}
        for t in txns:
            w = t['wallet']
            if w not in wallets:
                wallets[w] = {'tx':0, 'buy':0, 'vol':0}
            wallets[w]['tx'] += 1
            wallets[w]['vol'] += t['amount']
            if t['is_buy']:
                wallets[w]['buy'] += 1
        bot_count = 0
        total = len(wallets)
        for w, data in wallets.items():
            if data['tx'] > 10 or (data['buy']/data['tx'] > 0.9 and data['tx'] > 5):
                bot_count += 1
        bot_ratio = bot_count / total if total > 0 else 0
        bot_score = min(100, bot_ratio * 100)
        organic_conf = max(0.0, 1.0 - (bot_ratio * 0.8))
        return bot_score, organic_conf

    def _score(self, vol, accel, bot, organic):
        v5 = min(1.0, vol['5s'] / 500)
        v30 = min(1.0, vol['30s'] / 1000)
        v5m = min(1.0, vol['5m'] / 2000)
        vol_score = (v5*0.5 + v30*0.3 + v5m*0.2) * 100
        accel_score = min(100, accel * 50)
        bot_penalty = bot * 0.3
        organic_mult = 0.5 + (organic * 0.5)
        raw = (vol_score * 0.4 + accel_score * 0.4) * organic_mult
        return int(max(0, min(100, raw - bot_penalty)))

    def _confidence(self, txns):
        if len(txns) < 5: return 0.3
        elif len(txns) < 20: return 0.5
        elif len(txns) < 50: return 0.7
        elif len(txns) < 100: return 0.85
        else: return 0.95

    def _default(self, reason):
        return {
            'volume_velocity_5s': 0,
            'volume_velocity_30s': 0,
            'volume_velocity_5m': 0,
            'buyer_acceleration': 0,
            'bot_activity_score': 0,
            'organic_confidence': 0,
            'momentum_score': 0,
            'confidence_interval': 0,
            'error': reason
        }
