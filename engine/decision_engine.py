import asyncpg
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DecisionEngine:
    def __init__(self, db_pool, initial_weights=None):
        self.db_pool = db_pool
        self.weights = initial_weights or {'security': 0.20, 'liquidity': 0.25, 'momentum': 0.25, 'wallet': 0.15, 'social': 0.15}
        self.thresholds = {'act_min': 55, 'watch_min': 30, 'confidence_min': 0.50}
        self.risk_per_trade = 0.02

    async def evaluate_token(self, token_id, portfolio_value):
        try:
            scores = await self._fetch_all_scores(token_id)
            if not scores:
                return self._default(token_id, "Missing scores")
            opp_score, confidence = self._calculate_opportunity_score(scores)
            decision, reasoning = self._make_decision(opp_score, confidence)
            pos_size = self._calculate_position_size(opp_score, portfolio_value, decision)
            return {
                'token_id': token_id,
                'opportunity_score': opp_score,
                'confidence': confidence,
                'decision': decision,
                'position_size': pos_size,
                'reasoning': reasoning
            }
        except Exception as e:
            logger.error(f"Decision error: {e}")
            return self._default(token_id, str(e))

    async def _fetch_all_scores(self, token_id):
        async with self.db_pool.acquire() as conn:
            row = await conn.fetchrow("""
                SELECT s.security_score, l.liquidity_score, m.momentum_score,
                       w.wallet_score, so.social_score
                FROM tokens t
                LEFT JOIN security_checks s ON s.token_id = t.id
                LEFT JOIN liquidity_scores l ON l.token_id = t.id
                LEFT JOIN momentum_scores m ON m.token_id = t.id
                LEFT JOIN wallet_intel w ON w.token_id = t.id
                LEFT JOIN social_scores so ON so.token_id = t.id
                WHERE t.id = $1
            """, token_id)
            return dict(row) if row else {}

    def _calculate_opportunity_score(self, scores):
        security = scores.get('security_score', 0) or 0
        liquidity = scores.get('liquidity_score', 0) or 0
        momentum = scores.get('momentum_score', 0) or 0
        wallet = scores.get('wallet_score', 0) or 0
        social = scores.get('social_score', 0) or 0
        weights = self.weights
        weighted = (security * weights['security'] +
                    liquidity * weights['liquidity'] +
                    momentum * weights['momentum'] +
                    wallet * weights['wallet'] +
                    social * weights['social'])
        confidence = 0.5 + (sum(1 for v in scores.values() if v is not None) / 10) * 0.5
        return int(round(weighted)), min(0.99, confidence)

    def _make_decision(self, score, confidence):
        if score >= self.thresholds['act_min'] and confidence >= self.thresholds['confidence_min']:
            return 'ACT', f"Score {score} ≥ {self.thresholds['act_min']}"
        elif score >= self.thresholds['watch_min']:
            return 'WATCH', f"Score {score} between {self.thresholds['watch_min']} and {self.thresholds['act_min']}"
        else:
            return 'REJECT', f"Score {score} < {self.thresholds['watch_min']}"

    def _calculate_position_size(self, score, portfolio_value, decision):
        if decision != 'ACT' or portfolio_value <= 0:
            return 0.0
        score_scale = (score - 50) / 50
        max_pos = portfolio_value * self.risk_per_trade
        return max_pos * max(0.5, min(1.0, score_scale))

    def _default(self, token_id, reason):
        return {
            'token_id': token_id,
            'opportunity_score': 0,
            'confidence': 0,
            'decision': 'REJECT',
            'position_size': 0,
            'reasoning': reason
        }
