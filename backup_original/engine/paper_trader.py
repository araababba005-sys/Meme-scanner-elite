import asyncpg
import logging
import math
from datetime import datetime

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PaperTradingSimulator:
    def __init__(self, db_pool, initial_capital=1000):
        self.db_pool = db_pool
        self.capital = initial_capital
        self.positions = {}
        self.closed_positions = []
        self.portfolio_value = initial_capital

    async def execute_signal(self, token_id, token_mint, decision, position_size, entry_price):
        if decision != 'ACT' or position_size <= 0:
            return {'executed': False, 'reason': 'Not ACT'}
        if position_size > self.capital:
            position_size = self.capital * 0.9
        if position_size < 1:
            return {'executed': False, 'reason': 'Insufficient capital'}
        slippage = 0.02
        gas = 0.001
        actual_price = entry_price * (1 + slippage)
        pos = {
            'token_id': token_id,
            'token_mint': token_mint,
            'entry_price': actual_price,
            'entry_time': datetime.now(),
            'position_size': position_size,
            'slippage': slippage,
            'gas_cost': gas,
            'status': 'OPEN'
        }
        self.positions[token_id] = pos
        self.capital -= position_size
        self.capital -= gas
        await self._store_trade(token_id, actual_price, position_size, slippage, gas)
        return {
            'executed': True,
            'entry_price': actual_price,
            'position_size': position_size,
            'slippage': slippage,
            'gas_cost': gas,
            'remaining_capital': self.capital
        }

    async def close_position(self, token_id, exit_price):
        if token_id not in self.positions:
            return {'executed': False, 'reason': 'Position not found'}
        pos = self.positions[token_id]
        if pos['status'] != 'OPEN':
            return {'executed': False, 'reason': 'Already closed'}
        entry = pos['entry_price']
        size = pos['position_size']
        gas = pos['gas_cost']
        exit_slippage = 0.03
        actual_exit = exit_price * (1 - exit_slippage)
        gross = actual_exit * size
        pnl = gross - (entry * size) - gas - 0.001
        pnl_pct = (pnl / (entry * size)) * 100
        pos['status'] = 'CLOSED'
        pos['exit_price'] = actual_exit
        pos['exit_time'] = datetime.now()
        pos['profit_loss'] = pnl
        pos['profit_percent'] = pnl_pct
        pos['win'] = pnl > 0
        self.capital += gross - 0.001
        self.portfolio_value = self.capital
        self.closed_positions.append(pos)
        del self.positions[token_id]
        await self._update_trade(token_id, actual_exit, pnl, pnl_pct)
        return {
            'executed': True,
            'profit_loss': pnl,
            'profit_percent': pnl_pct,
            'win': pnl > 0,
            'exit_price': actual_exit,
            'new_capital': self.capital
        }

    async def _store_trade(self, token_id, price, size, slippage, gas):
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                INSERT INTO paper_trades (token_id, entry_price, position_size, slippage, gas_cost)
                VALUES ($1, $2, $3, $4, $5)
            """, token_id, price, size, slippage, gas)

    async def _update_trade(self, token_id, exit_price, pnl, pnl_pct):
        async with self.db_pool.acquire() as conn:
            await conn.execute("""
                UPDATE paper_trades
                SET exit_price = $1, exit_time = NOW(), profit_loss = $2, profit_percent = $3, win = $4
                WHERE token_id = $5 AND exit_time IS NULL
            """, exit_price, pnl, pnl_pct, pnl > 0, token_id)

    def get_performance_metrics(self):
        if not self.closed_positions:
            return {
                'total_trades': 0,
                'win_rate': 0,
                'total_pnl': 0,
                'average_win': 0,
                'average_loss': 0,
                'sharpe_ratio': 0,
                'max_drawdown': 0,
                'current_capital': self.capital,
                'portfolio_value': self.portfolio_value
            }
        total = len(self.closed_positions)
        wins = [p for p in self.closed_positions if p['win']]
        losses = [p for p in self.closed_positions if not p['win']]
        win_rate = len(wins) / total if total > 0 else 0
        total_pnl = sum(p['profit_loss'] for p in self.closed_positions)
        avg_win = sum(p['profit_loss'] for p in wins) / len(wins) if wins else 0
        avg_loss = sum(p['profit_loss'] for p in losses) / len(losses) if losses else 0
        returns = [p['profit_percent'] for p in self.closed_positions]
        if len(returns) > 1:
            mean = sum(returns) / len(returns)
            std = math.sqrt(sum((r - mean) ** 2 for r in returns) / (len(returns) - 1))
            sharpe = mean / std if std > 0 else 0
        else:
            sharpe = 0
        return {
            'total_trades': total,
            'win_rate': win_rate,
            'total_pnl': total_pnl,
            'average_win': avg_win,
            'average_loss': avg_loss,
            'sharpe_ratio': sharpe,
            'max_drawdown': 0,
            'current_capital': self.capital,
            'portfolio_value': self.portfolio_value
        }
