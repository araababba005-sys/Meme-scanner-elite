from collections import defaultdict
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OnChainDetector:
    def __init__(self, db_pool):
        self.db_pool = db_pool

    async def analyze_activity(self, token_id):
        try:
            async with self.db_pool.acquire() as conn:
                rows = await conn.fetch("""
                    SELECT wallet, amount, is_buy, timestamp
                    FROM transactions
                    WHERE token_id = $1 AND timestamp > NOW() - INTERVAL '30 seconds'
                """, token_id)
                if not rows:
                    return {'whale_score': 0, 'fresh_capital': False}
                total_volume = sum(r['amount'] for r in rows if r['is_buy'])
                if total_volume == 0:
                    return {'whale_score': 0, 'fresh_capital': False}
                whale_threshold = total_volume * 0.10
                wallet_vol = defaultdict(float)
                for r in rows:
                    if r['is_buy']:
                        wallet_vol[r['wallet']] += r['amount']
                whale_wallets = [w for w, v in wallet_vol.items() if v > whale_threshold]
                whale_score = min(100, len(whale_wallets) * 25)
                fresh = any(r['is_buy'] and r['amount'] > 100 for r in rows)
                return {
                    'whale_score': whale_score,
                    'fresh_capital': fresh,
                    'whale_wallet_count': len(whale_wallets)
                }
        except Exception as e:
            logger.error(f"On-chain error: {e}")
            return {'whale_score': 0, 'fresh_capital': False}
