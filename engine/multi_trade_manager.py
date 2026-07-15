import asyncio

class MultiTradeManager:
    def __init__(self):
        self.positions = []
        self.watchlist = []
    
    async def add_watch(self, token, score):
        self.watchlist.append({
            "token": token,
            "score": score,
            "added_at": asyncio.get_event_loop().time()
        })
    
    async def update_positions(self):
        for position in self.positions:
            current_price = position["token"].get("price_usd", 0)
            entry_price = position["entry_price"]
            
            if current_price > position.get("peak_price", entry_price):
                position["peak_price"] = current_price
            
            if position.get("peak_price", entry_price) * 0.95 > current_price:
                await self.exit_position(position)
            
            if current_price >= entry_price * 1.10:
                position["stop_loss"] = entry_price
    
    async def exit_position(self, position):
        self.positions.remove(position)
