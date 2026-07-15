import aiohttp
from typing import Dict, Any

class LiquidityAgent:
    def __init__(self):
        self.dexscreener_url = "https://api.dexscreener.com/latest/dex/tokens"
    
    async def get_liquidity_data(self, token_address: str) -> Dict[str, Any]:
        async with aiohttp.ClientSession() as session:
            try:
                url = f"{self.dexscreener_url}/{token_address}"
                async with session.get(url) as response:
                    data = await response.json()
                    
                    if not data.get("pairs"):
                        return {
                            "liquidity_usd": 0,
                            "market_cap": 0,
                            "price_usd": 0,
                            "volume_24h": 0,
                            "score": 0
                        }
                    
                    pair = data["pairs"][0]
                    liquidity_usd = float(pair.get("liquidity", {}).get("usd", 0))
                    market_cap = float(pair.get("marketCap", 0))
                    price_usd = float(pair.get("priceUsd", 0))
                    volume_24h = float(pair.get("volume", {}).get("h24", 0))
                    
                    score = 0
                    if liquidity_usd > 100000:
                        score += 30
                    elif liquidity_usd > 50000:
                        score += 20
                    elif liquidity_usd > 20000:
                        score += 10
                    
                    if market_cap > 1000000:
                        score += 30
                    elif market_cap > 500000:
                        score += 20
                    elif market_cap > 100000:
                        score += 10
                    
                    if volume_24h > 500000:
                        score += 40
                    elif volume_24h > 100000:
                        score += 20
                    
                    return {
                        "liquidity_usd": liquidity_usd,
                        "market_cap": market_cap,
                        "price_usd": price_usd,
                        "volume_24h": volume_24h,
                        "score": min(100, score),
                        "pair": pair
                    }
                    
            except Exception as e:
                return {
                    "liquidity_usd": 0,
                    "market_cap": 0,
                    "price_usd": 0,
                    "volume_24h": 0,
                    "score": 0,
                    "error": str(e)
                }
