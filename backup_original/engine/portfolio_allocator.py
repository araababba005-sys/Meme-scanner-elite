from typing import List, Dict

class PortfolioAllocator:
    def __init__(self, max_positions: int = 200):
        self.max_positions = max_positions

    def allocate(self, capital: float, signals: List[Dict]) -> List[Dict]:
        if not signals:
            return []
        act_signals = [s for s in signals if s.get('decision') == 'ACT' and s.get('opportunity_score', 0) >= 55]
        if not act_signals:
            return []
        act_signals.sort(key=lambda x: x['opportunity_score'], reverse=True)
        selected = act_signals[:self.max_positions]
        total_score = sum(s['opportunity_score'] for s in selected)
        if total_score == 0:
            return []
        min_pos = 0.02
        max_pos = capital * 0.10
        for s in selected:
            raw_share = s['opportunity_score'] / total_score
            position = capital * raw_share
            if position < min_pos:
                position = min_pos
            if position > max_pos:
                position = max_pos
            if s.get('opportunity_score', 0) > 80 or s.get('momentum_score', 0) > 80:
                s['is_potential_runner'] = True
                position = position * 1.5
            else:
                s['is_potential_runner'] = False
            s['position_size'] = round(position, 2)
        total_allocated = sum(s['position_size'] for s in selected)
        if total_allocated > capital:
            excess = total_allocated - capital
            largest = max(selected, key=lambda x: x['position_size'])
            largest['position_size'] = max(min_pos, largest['position_size'] - excess)
        return selected

    def _kelly_criterion(self, win_rate=0.65, avg_win=0.25, avg_loss=0.15):
        if avg_loss == 0:
            return 0.25
        b = avg_win / avg_loss
        p = win_rate
        q = 1 - p
        f = (p * b - q) / b
        return max(0.01, min(0.25, f))
