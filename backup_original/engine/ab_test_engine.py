import random
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ABTestEngine:
    def __init__(self, db_pool):
        self.db_pool = db_pool
        self.strategies = [
            {'name': 'Aggressive', 'weights': {'momentum': 0.35, 'social': 0.25, 'security': 0.15, 'liquidity': 0.15, 'wallet': 0.10}},
            {'name': 'Conservative', 'weights': {'security': 0.30, 'liquidity': 0.25, 'momentum': 0.20, 'social': 0.15, 'wallet': 0.10}},
            {'name': 'Social-First', 'weights': {'social': 0.35, 'momentum': 0.25, 'security': 0.15, 'liquidity': 0.15, 'wallet': 0.10}},
            {'name': 'Whale-First', 'weights': {'wallet': 0.30, 'momentum': 0.25, 'security': 0.20, 'liquidity': 0.15, 'social': 0.10}},
        ]
        self.performance = {s['name']: {'wins': 0, 'losses': 0, 'total_pnl': 0} for s in self.strategies}

    def get_strategy(self):
        total_trades = sum(s['wins'] + s['losses'] for s in self.performance.values())
        if total_trades < 100:
            return random.choice(self.strategies)
        weights = []
        for s in self.strategies:
            wins = self.performance[s['name']]['wins']
            losses = self.performance[s['name']]['losses']
            total = wins + losses
            wr = wins / total if total > 0 else 0.5
            weights.append(wr + 0.2)
        total_w = sum(weights)
        weights = [w / total_w for w in weights]
        return random.choices(self.strategies, weights=weights, k=1)[0]

    async def record_outcome(self, strategy_name, win, pnl):
        self.performance[strategy_name]['wins'] += 1 if win else 0
        self.performance[strategy_name]['losses'] += 0 if win else 1
        self.performance[strategy_name]['total_pnl'] += pnl
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO ab_test_results (strategy_name, win, profit_loss)
                VALUES ($1, $2, $3)
            """, strategy_name, win, pnl)
