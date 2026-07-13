from typing import List, Dict

class MultiTradeManager:
    def __init__(self, paper_trader):
        self.trader = paper_trader
        self.open_positions = {}
        self.peak_prices = {}
        self.breakeven_locks = {}
        self.runner_flags = {}

    async def execute_signals(self, signals: List[Dict], price_fetcher):
        executed = []
        for signal in signals:
            token_id = signal['token_id']
            token_mint = signal['token_mint']
            size = signal['position_size']
            is_runner = signal.get('is_potential_runner', False)
            entry_price = signal.get('entry_price')
            if not entry_price:
                entry_price = await price_fetcher(token_mint)
            result = await self.trader.execute_signal(
                token_id, token_mint, 'ACT', size, entry_price
            )
            if result['executed']:
                self.open_positions[token_id] = {
                    'token_id': token_id,
                    'token_mint': token_mint,
                    'entry_price': result['entry_price'],
                    'size': size,
                    'entry_time': result.get('entry_time'),
                    'is_runner': is_runner
                }
                self.peak_prices[token_id] = result['entry_price']
                self.runner_flags[token_id] = is_runner
                executed.append(result)
        return executed

    async def check_and_close_all(self, price_fetcher):
        closed = []
        for token_id, pos in list(self.open_positions.items()):
            current_price = await price_fetcher(pos['token_mint'])
            if not current_price:
                continue
            pnl_pct = (current_price - pos['entry_price']) / pos['entry_price'] * 100

            if current_price > self.peak_prices.get(token_id, 0):
                self.peak_prices[token_id] = current_price

            peak = self.peak_prices.get(token_id, pos['entry_price'])
            trailing_dd = (peak - current_price) / peak * 100 if peak > 0 else 0

            is_runner = False
            if pnl_pct >= 100:
                is_runner = True
                self.runner_flags[token_id] = True

            if pnl_pct >= 50:
                self.breakeven_locks[token_id] = pos['entry_price']

            locked_price = self.breakeven_locks.get(token_id, 0)
            if locked_price > 0 and current_price < locked_price:
                result = await self.trader.close_position(token_id, current_price)
                if result['executed']:
                    closed.append(result)
                    del self.open_positions[token_id]
                    if token_id in self.peak_prices:
                        del self.peak_prices[token_id]
                    if token_id in self.breakeven_locks:
                        del self.breakeven_locks[token_id]
                    if token_id in self.runner_flags:
                        del self.runner_flags[token_id]
                continue

            if is_runner or self.runner_flags.get(token_id, False):
                if trailing_dd >= 40:
                    result = await self.trader.close_position(token_id, current_price)
                    if result['executed']:
                        closed.append(result)
                        del self.open_positions[token_id]
                        if token_id in self.peak_prices:
                            del self.peak_prices[token_id]
                        if token_id in self.breakeven_locks:
                            del self.breakeven_locks[token_id]
                        if token_id in self.runner_flags:
                            del self.runner_flags[token_id]
                continue

            if pnl_pct >= 25:
                result = await self.trader.close_position(token_id, current_price)
                if result['executed']:
                    closed.append(result)
                    del self.open_positions[token_id]
                    if token_id in self.peak_prices:
                        del self.peak_prices[token_id]
            elif pnl_pct <= -15:
                result = await self.trader.close_position(token_id, current_price)
                if result['executed']:
                    closed.append(result)
                    del self.open_positions[token_id]
                    if token_id in self.peak_prices:
                        del self.peak_prices[token_id]
            elif trailing_dd >= 20:
                result = await self.trader.close_position(token_id, current_price)
                if result['executed']:
                    closed.append(result)
                    del self.open_positions[token_id]
                    if token_id in self.peak_prices:
                        del self.peak_prices[token_id]

        return closed
