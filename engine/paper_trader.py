class PaperTrader:
    def __init__(self):
        self.balance = 10000
        self.positions = []
    
    async def execute_buy(self, token, score):
        slippage = 0.01
        gas_cost = 0.001
        position_size = (score / 100) * 200
        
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
            "score": score
        }
        self.positions.append(position)
        return position
