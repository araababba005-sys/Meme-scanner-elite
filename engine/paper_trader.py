class PaperTrader:
    def __init__(self):
        self.balance = 100.0  # $100 paper balance
        self.positions = []
        self.total_trades = 0
        self.winning_trades = 0
    
    async def execute_buy(self, token, score):
        slippage = 0.01
        gas_cost = 0.001
        position_size = (score / 100) * 2  # Max $2 per trade (2% of $100)
        
        if position_size > self.balance:
            position_size = self.balance
        
        self.balance -= position_size * (1 + slippage)
        self.balance -= gas_cost
        
        position = {
            "token": token,
            "entry_price": token.get("price_usd", 0),
            "size": position_size,
            "slippage": slippage,
            "gas_cost": gas_cost,
            "score": score,
            "peak_price": token.get("price_usd", 0)
        }
        self.positions.append(position)
        self.total_trades += 1
        return position
    
    async def close_position(self, position, exit_price):
        profit = (exit_price - position["entry_price"]) * position["size"]
        self.balance += position["size"] + profit
        self.positions.remove(position)
        if profit > 0:
            self.winning_trades += 1
        return profit
    
    def get_stats(self):
        win_rate = (self.winning_trades / self.total_trades * 100) if self.total_trades > 0 else 0
        return {
            "balance": self.balance,
            "total_trades": self.total_trades,
            "win_rate": win_rate,
            "positions": len(self.positions)
        }
