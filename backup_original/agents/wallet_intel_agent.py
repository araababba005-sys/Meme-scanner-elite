import asyncpg
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class WalletIntelAgent:
    def __init__(self, db_pool):
        self.db_pool = db_pool
        self.smart_wallets = set()

    async def analyze_token(self, token_id, token_mint):
        try:
            holders = await self._get_holders(token_id)
            if not holders:
                return self._default("No holders")
            conc = self._concentration(holders)
            smart = 0
            cluster = False
            score = self._score_wallet(conc, smart, cluster)
            return {
                'token_id': token_id,
                'holder_concentration': conc,
                'smart_wallet_count': smart,
                'insider_cluster_detected': cluster,
                'wallet_score': score
            }
        except Exception as e:
            logger.error(f"Wallet error: {e}")
            return self._default(str(e))

    async def _get_holders(self, token_id):
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT wallet, SUM(amount) as total_held
                FROM transactions
                WHERE token_id = $1
                GROUP BY wallet
                ORDER BY total_held DESC
                LIMIT 50
            """, token_id)
        return [dict(r) for r in rows]

    def _concentration(self, holders):
        if not holders:
            return 0.0
        total = sum(h['total_held'] for h in holders)
        if total == 0:
            return 0.0
        top10 = sum(h['total_held'] for h in holders[:10])
        return top10 / total

    def _score_wallet(self, conc, smart, cluster):
        score = 50
        if conc > 0.5:
            score -= 30
        elif conc > 0.3:
            score -= 10
        if smart > 0:
            score += min(20, smart * 10)
        if cluster:
            score -= 20
        return max(0, min(100, score))

    def _default(self, reason):
        return {
            'holder_concentration': 0,
            'smart_wallet_count': 0,
            'insider_cluster_detected': False,
            'wallet_score': 0,
            'error': reason
        }
