import asyncio
import aiohttp
import json
import logging
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PairListener:
    def __init__(self, db_pool):
        self.db_pool = db_pool
        self.ws_url = "wss://ws.dexscreener.com"
        self.chains = ["solana", "base", "bsc", "arbitrum", "ethereum"]
        self.running = False

    async def start(self):
        self.running = True
        await asyncio.gather(
            self._listen_dexscreener(),
            self._listen_pump_fun()
        )

    async def _listen_dexscreener(self):
        async with aiohttp.ClientSession() as session:
            async with session.ws_connect(self.ws_url) as ws:
                for chain in self.chains:
                    await ws.send_json({"type": "subscribe", "channel": f"new-pairs-{chain}"})
                logger.info(f"📡 DexScreener listening on {len(self.chains)} chains")
                async for msg in ws:
                    if msg.type == aiohttp.WSMsgType.TEXT:
                        data = json.loads(msg.data)
                        await self.process_pair(data)
                    elif msg.type in (aiohttp.WSMsgType.CLOSED, aiohttp.WSMsgType.ERROR):
                        break

    async def _listen_pump_fun(self):
        while self.running:
            try:
                async with aiohttp.ClientSession() as session:
                    url = "https://frontend-api.pump.fun/coins"
                    async with session.get(url) as resp:
                        if resp.status == 200:
                            data = await resp.json()
                            for coin in data:
                                if coin.get('createdAt', 0) > (datetime.now().timestamp() - 5):
                                    await self.process_pair({
                                        'pair': {
                                            'baseToken': {
                                                'address': coin['mint'],
                                                'symbol': coin['symbol'],
                                                'name': coin['name']
                                            },
                                            'chainId': 'solana',
                                            'liquidity': {'usd': coin.get('liquidity', 1000)},
                                            'priceUsd': coin.get('price', 0),
                                            'marketCap': coin.get('marketCap', 0)
                                        }
                                    })
            except Exception as e:
                logger.error(f"Pump.fun error: {e}")
            await asyncio.sleep(2)

    async def process_pair(self, data):
        try:
            pair = data.get('pair', {})
            base = pair.get('baseToken', {})
            chain = pair.get('chainId', 'unknown')
            token_mint = base.get('address')
            token_symbol = base.get('symbol')
            token_name = base.get('name')
            liquidity_usd = float(pair.get('liquidity', {}).get('usd', 0) or 0)
            price_usd = float(pair.get('priceUsd', 0) or 0)
            market_cap = float(pair.get('marketCap', 0) or 0)
            if liquidity_usd < 1000:
                return
            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO tokens (mint, symbol, name, chain, created_at, detected_at)
                    VALUES ($1, $2, $3, $4, NOW(), NOW())
                    ON CONFLICT (mint) DO UPDATE SET detected_at = NOW()
                """, token_mint, token_symbol, token_name, chain)
                score = self._score_liquidity(liquidity_usd, market_cap)
                await conn.execute("""
                    INSERT INTO liquidity_scores (token_id, liquidity_usd, market_cap_usd, price_usd, liquidity_score)
                    SELECT id, $1, $2, $3, $4 FROM tokens WHERE mint = $5
                """, liquidity_usd, market_cap, price_usd, score, token_mint)
            logger.info(f"✅ New pair: {token_symbol} on {chain} (${liquidity_usd:,.0f})")
        except Exception as e:
            logger.error(f"Pair error: {e}")

    def _score_liquidity(self, liq, mcap):
        if liq >= 100000:
            s = 100
        elif liq >= 50000:
            s = 80
        elif liq >= 10000:
            s = 60
        elif liq >= 5000:
            s = 40
        elif liq >= 1000:
            s = 20
        else:
            s = 10
        if mcap > 1000000:
            s = min(100, s + 20)
        elif mcap > 100000:
            s = min(100, s + 10)
        return min(100, s)
