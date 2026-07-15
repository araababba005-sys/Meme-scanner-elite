import aiohttp
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class FeeOptimizer:
    def __init__(self, helius_api_key):
        self.helius_api_key = helius_api_key

    async def get_optimal_fee(self):
        try:
            async with aiohttp.ClientSession() as session:
                url = f"https://api.helius.xyz/v0/fees"
                params = {"api-key": self.helius_api_key}
                async with session.get(url, params=params) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return {'priority_fee': int(data.get('priorityFee', 10000) * 1.2), 'base_fee': data.get('baseFee', 5000)}
        except:
            pass
        return {'priority_fee': 15000, 'base_fee': 5000}
