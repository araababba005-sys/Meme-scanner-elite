import aiohttp
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class JitoExecutor:
    def __init__(self):
        self.jito_url = "https://mainnet.block-engine.jito.wtf/api/v1/bundles"

    async def send_bundle(self, transactions):
        try:
            async with aiohttp.ClientSession() as session:
                payload = {"transactions": transactions, "tip": 100000}
                async with session.post(self.jito_url, json=payload) as resp:
                    if resp.status == 200:
                        data = await resp.json()
                        return {'success': True, 'bundle_id': data.get('bundle_id')}
                    return {'success': False}
        except Exception as e:
            logger.error(f"Jito error: {e}")
            return {'success': False}
