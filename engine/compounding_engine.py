class CompoundingEngine:
    def __init__(self, paper_trader):
        self.trader = paper_trader
        self.initial_capital = paper_trader.capital
        self.total_profit = 0

    def compound(self):
        current = self.trader.capital
        self.total_profit = current - self.initial_capital
        return current

    def get_stats(self):
        return {
            'initial_capital': self.initial_capital,
            'current_capital': self.trader.capital,
            'total_profit': self.total_profit,
            'roi': (self.total_profit / self.initial_capital * 100) if self.initial_capital > 0 else 0
        }
