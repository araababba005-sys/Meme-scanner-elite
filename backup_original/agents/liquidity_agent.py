import aiohttp
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LiquidityAgent:
    def __init__(self):
        self.dexscreener_url = "https://api.dexscreener.com/latest/dex"

    async def check_token(self, token_mint: str, chain: str = "solana"):
        try:
            async with aiohttp.ClientSession() as session:
                chains = [chain, "solana", "base", "bsc", "arbitrum"]
                for c in chains:
                    url = f"{self.dexscreener_url}/tokens/{c}/{token_mint}"
                    async with session.get(url) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            if data.get('pairs'):
                                best = data['pairs'][0]
                                liq = float(best.get('liquidity', {}).get('usd', 0) or 0)
                                mcap = float(best.get('marketCap', 0) or 0)
                                price = float(best.get('priceUsd', 0) or 0)
                                if liq >= 100000:
                                    sc = 100
                                elif liq >= 50000:
                                    sc = 80
                                elif liq >= 10000:
                                    sc = 60
                                elif liq >= 5000:
                                    sc = 40
                                elif liq >= 1000:
                                    sc = 20
                                else:
                                    sc = 10
                                if mcap > 1000000:
                                    sc = min(100, sc + 20)
                                elif mcap > 100000:
                                    sc = min(100, sc + 10)
                                return {
                                    'liquidity_usd': liq,
                                    'market_cap_usd': mcap,
                                    'price_usd': price,
                                    'liquidity_score': min(100, sc)
                                }
                return self._default("No pairs")
        except Exception as e:
            logger.error(f"Liquidity error: {e}")
            return self._default(str(e))

    def _default(self, reason):
        return {
            'liquidity_usd': 0,
            'market_cap_usd': 0,
            'price_usd': 0,
            'liquidity_score': 0,
            'error': reason
        }
