import asyncio
import json
import aiohttp
from typing import List, Dict

class PairListener:
    def __init__(self):
        self.new_tokens = []
        self.ws_url = "wss://api.dexscreener.com/ws"
        self.running = False
    
    async def listen_for_pairs(self):
        self.running = True
        while self.running:
            await asyncio.sleep(60)
            pass
    
    def get_new_tokens(self) -> List[Dict]:
        tokens = self.new_tokens.copy()
        self.new_tokens.clear()
        return tokens
