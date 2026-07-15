import asyncio

class PortfolioAllocator:
    def __init__(self):
        self.positions = []
        self.max_positions = 200
    
    async def allocate_position(self, token, decision):
        if len(self.positions) >= self.max_positions:
            await self.liquidate_worst()
        
        self.positions.append({
            "token": token,
            "score": decision["score"],
            "allocated": decision["score"] / 100 * 100,
            "timestamp": asyncio.get_event_loop().time()
        })
    
    async def liquidate_worst(self):
        if self.positions:
            self.positions.sort(key=lambda x: x["score"])
            self.positions.pop(0)
    
    async def rebalance(self):
        pass
