import asyncio
import logging
import os
from dotenv import load_dotenv
import asyncpg

from agents.security_agent import SecurityAgent
from agents.liquidity_agent import LiquidityAgent
from agents.momentum_agent import MomentumAgent
from agents.wallet_intel_agent import WalletIntelAgent
from agents.social_agent import SocialAgent
from agents.pair_listener import PairListener
from agents.dev_tracker import DevTracker
from agents.onchain_detector import OnChainDetector

from engine.decision_engine import DecisionEngine
from engine.paper_trader import PaperTradingSimulator
from engine.portfolio_allocator import PortfolioAllocator
from engine.multi_trade_manager import MultiTradeManager
from engine.compounding_engine import CompoundingEngine
from engine.jito_executor import JitoExecutor
from engine.fee_optimizer import FeeOptimizer
from engine.ab_test_engine import ABTestEngine
from engine.wallet_router import WalletRouter

load_dotenv()
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EliteOrchestrator:
    def __init__(self):
        self.db_pool = None
        self.scan_interval = 1
        self.paper_trading_capital = 1000

    async def initialize(self):
        logger.info("Initializing Elite Orchestrator...")

        # DIRECT CONNECTION STRING (The 'dsn' method)
        self.db_pool = await asyncpg.create_pool(
            dsn="postgresql://postgres.ayafnaesthtbpvvwkxml:MemeScanner2026!@db.ayafnaesthtbpvvwkxml.supabase.co:5432/postgres"
        )

        self.security = SecurityAgent(os.getenv('HELIUS_API_KEY'))
        self.liquidity = LiquidityAgent()
        self.momentum = MomentumAgent(self.db_pool)
        self.wallet = WalletIntelAgent(self.db_pool)
        self.social = SocialAgent(self.db_pool, os.getenv('TWITTER_BEARER'))
        self.dev = DevTracker(self.db_pool, os.getenv('HELIUS_API_KEY'))
        self.onchain = OnChainDetector(self.db_pool)
        self.decision = DecisionEngine(self.db_pool)
        self.paper = PaperTradingSimulator(self.db_pool, self.paper_trading_capital)
        self.allocator = PortfolioAllocator(max_positions=200)
        self.multi_manager = MultiTradeManager(self.paper)
        self.compounder = CompoundingEngine(self.paper)
        self.ab_test = ABTestEngine(self.db_pool)
        self.jito = JitoExecutor()
        self.fee_opt = FeeOptimizer(os.getenv('HELIUS_API_KEY'))
        self.wallet_router = WalletRouter(num_wallets=3)
        self.pair_listener = PairListener(self.db_pool)
        logger.info("✅ All elite components initialized.")

    async def scan_new_tokens(self):
        async with self.db_pool.acquire() as conn:
            rows = await conn.fetch("""
                SELECT t.id, t.mint, t.symbol, t.name, t.chain
                FROM tokens t
                LEFT JOIN combined_scores c ON c.token_id = t.id
                WHERE t.created_at > NOW() - INTERVAL '5 minutes'
                AND c.id IS NULL
                ORDER BY t.created_at DESC
                LIMIT 200
            """)
            return [dict(row) for row in rows]

    async def analyze_token(self, token):
        try:
            token_id = token['id']
            token_mint = token['mint']
            token_symbol = token.get('symbol', 'UNKNOWN')
            token_name = token.get('name', '')
            chain = token.get('chain', 'solana')
            logger.info(f"🔍 Analyzing {token_symbol}...")
            security = await self.security.check_token(token_mint)
            liquidity = await self.liquidity.check_token(token_mint, chain)
            momentum = await self.momentum.analyze_token(token_id, token_mint)
            wallet_intel = await self.wallet.analyze_token(token_id, token_mint)
            social = await self.social.analyze_token(token_id, token_symbol, token_name)
            dev = await self.dev.check_dev_activity(token_mint)
            onchain = await self.onchain.analyze_activity(token_id)

            async with self.db_pool.acquire() as conn:
                row = await conn.fetchrow("""
                    SELECT price_usd FROM liquidity_scores
                    WHERE token_id = $1 ORDER BY timestamp ASC LIMIT 1
                """, token_id)
                if row:
                    first_price = row['price_usd']
                    current_price = liquidity['price_usd']
                    if current_price > first_price * 2:
                        logger.info(f"⏭️ Skipping {token_symbol} – already pumped")
                        return None

            if not onchain.get('fresh_capital', False) and onchain.get('whale_score', 0) < 30:
                logger.info(f"⏭️ Skipping {token_symbol} – no fresh capital")
                return None

            scores = {
                'security_score': security['security_score'],
                'liquidity_score': liquidity['liquidity_score'],
                'momentum_score': momentum.get('momentum_score', 0),
                'wallet_score': wallet_intel.get('wallet_score', 0),
                'social_score': social.get('social_score', 0),
                'whale_score': onchain.get('whale_score', 0),
                'dev_score': dev.get('dev_score', 100)
            }
            decision = await self.decision.evaluate_token(token_id, self.paper.portfolio_value)
            decision['security_score'] = scores['security_score']
            decision['liquidity_score'] = scores['liquidity_score']
            decision['momentum_score'] = scores['momentum_score']
            decision['wallet_score'] = scores['wallet_score']
            decision['social_score'] = scores['social_score']
            decision['whale_score'] = scores['whale_score']
            decision['dev_score'] = scores['dev_score']

            async with self.db_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO combined_scores (
                        token_id, security_score, liquidity_score, momentum_score,
                        wallet_score, social_score, opportunity_score,
                        confidence_score, decision, position_size, reasoning
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9, $10, $11)
                """, token_id,
                    scores['security_score'], scores['liquidity_score'], scores['momentum_score'],
                    scores['wallet_score'], scores['social_score'],
                    decision['opportunity_score'], decision['confidence'],
                    decision['decision'], decision['position_size'], decision['reasoning']
                )
            return decision
        except Exception as e:
            logger.error(f"Analyze error: {e}")
            return None

    async def _get_current_price(self, token_mint):
        result = await self.liquidity.check_token(token_mint)
        return result.get('price_usd', 0.000001)

    async def rebalance_portfolio(self):
        logger.info("🔄 Rebalancing portfolio...")
        closed = await self.multi_manager.check_and_close_all(self._get_current_price)
        if closed:
            logger.info(f"💰 Closed {len(closed)} positions")
            for c in closed:
                await self.ab_test.record_outcome('default', c.get('win', False), c.get('profit_loss', 0))
            self.compounder.compound()
            stats = self.compounder.get_stats()
            logger.info(f"💎 Capital: ${stats['current_capital']:.2f} (ROI: {stats['roi']:.1f}%)")
        tokens = await self.scan_new_tokens()
        signals = []
        for token in tokens:
            decision = await self.analyze_token(token)
            if decision and decision.get('decision') == 'ACT':
                signals.append(decision)
        if signals:
            allocated = self.allocator.allocate(
                capital=self.paper.capital,
                signals=signals
            )
            if allocated:
                executed = await self.multi_manager.execute_signals(allocated, self._get_current_price)
                logger.info(f"📊 Rebalanced into {len(executed)} new positions")

    async def run_loop(self):
        asyncio.create_task(self.pair_listener.start())
        rebalance_counter = 0
        while True:
            try:
                tokens = await self.scan_new_tokens()
                if tokens:
                    logger.info(f"📥 Found {len(tokens)} new tokens")
                    for token in tokens:
                        await self.analyze_token(token)
                rebalance_counter += 1
                if rebalance_counter >= 10:
                    await self.rebalance_portfolio()
                    rebalance_counter = 0
                await asyncio.sleep(self.scan_interval)
            except KeyboardInterrupt:
                break
            except Exception as e:
                logger.error(f"Loop error: {e}")
                await asyncio.sleep(self.scan_interval * 2)

    async def shutdown(self):
        await self.db_pool.close()
        logger.info("Shutdown complete.")


async def main():
    orchestrator = EliteOrchestrator()
    try:
        await orchestrator.initialize()
        await orchestrator.run_loop()
    except KeyboardInterrupt:
        await orchestrator.shutdown()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        await orchestrator.shutdown()


if __name__ == "__main__":
    asyncio.run(main())
