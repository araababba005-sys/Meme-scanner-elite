import aiohttp
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DevTracker:
    def __init__(self, db_pool, helius_api_key):
        self.db_pool = db_pool
        self.helius_api_key = helius_api_key

    async def get_dev_wallet(self, token_mint):
        try:
            async with aiohttp.ClientSession() as session:
                url = f"https://api.helius.xyz/v0/tokens/{token_mint}/metadata"
                params = {"api-key": self.helius_api_key}
                async with session.get(url, params=params) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return data.get('mint_authority')
        except:
            pass
        return None

    async def check_dev_activity(self, token_mint):
        dev = await self.get_dev_wallet(token_mint)
        if not dev:
            return {'is_dumping': False, 'dev_score': 100}
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT COUNT(*) as sells, SUM(amount) as total_sold
                FROM transactions
                WHERE wallet = $1 AND is_buy = false
                  AND token_id IN (SELECT id FROM tokens WHERE mint = $2)
            """, dev, token_mint)
            sells = rows[0]['sells'] if rows else 0
            if sells > 0:
                return {'is_dumping': True, 'dev_score': max(0, 100 - sells * 20), 'sells': sells}
        return {'is_dumping': False, 'dev_score': 100}
