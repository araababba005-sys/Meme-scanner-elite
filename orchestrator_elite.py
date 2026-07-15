import asyncio
import asyncpg
import os
from dotenv import load_dotenv
from engine.db_connector import SupabaseConnector
from agents.security_agent import SecurityAgent
from agents.liquidity_agent import LiquidityAgent
from agents.momentum_agent import MomentumAgent
from agents.wallet_intel_agent import WalletIntelAgent
from agents.social_agent import SocialAgent
from agents.pair_listener import PairListener
from agents.dev_tracker import DevTracker
from agents.onchain_detector import OnchainDetector
from engine.decision_engine import DecisionEngine
from engine.paper_trader import PaperTrader
from engine.portfolio_allocator import PortfolioAllocator
from engine.multi_trade_manager import MultiTradeManager
from engine.compounding_engine import CompoundingEngine

load_dotenv()

class OrchestratorElite:
    def __init__(self):
        self.db = SupabaseConnector()
        self.db_pool = None
        self.security_agent = None
        self.liquidity_agent = None
        self.momentum_agent = None
        self.wallet_intel_agent = None
        self.social_agent = None
        self.pair_listener = None
        self.dev_tracker = None
        self.onchain_detector = None
        self.decision_engine = None
        self.paper_trader = None
        self.portfolio_allocator = None
        self.multi_trade_manager = None
        self.compounding_engine = None
        self.running = False
        
    async def initialize_database(self):
        try:
            await self.db.initialize()
            self.db_pool = await self.db.get_pool()
            print("✅ Database connection established")
            return True
        except Exception as e:
            print(f"❌ Database connection failed: {e}")
            return False
    
    async def initialize_agents(self):
        self.security_agent = SecurityAgent(self.db_pool)
        self.liquidity_agent = LiquidityAgent()
        self.momentum_agent = MomentumAgent()
        self.wallet_intel_agent = WalletIntelAgent()
        self.social_agent = SocialAgent()
        self.pair_listener = PairListener()
        self.dev_tracker = DevTracker()
        self.onchain_detector = OnchainDetector()
        self.decision_engine = DecisionEngine()
        self.paper_trader = PaperTrader()
        self.portfolio_allocator = PortfolioAllocator()
        self.multi_trade_manager = MultiTradeManager()
        self.compounding_engine = CompoundingEngine()
        print("✅ All agents initialized")
    
    async def analyze_token(self, token_address):
        security_score = await self.security_agent.check_token(token_address)
        if security_score["score"] < 50:
            return {"action": "REJECT", "reason": "Security risk"}
        
        liquidity_data = await self.liquidity_agent.get_liquidity_data(token_address)
        if liquidity_data["liquidity_usd"] < 50000:
            return {"action": "REJECT", "reason": "Low liquidity"}
        
        momentum_score = await self.momentum_agent.analyze_momentum(token_address)
        wallet_score = await self.wallet_intel_agent.analyze_holders(token_address)
        social_score = await self.social_agent.get_sentiment(token_address)
        dev_risk = await self.dev_tracker.check_dev_activity(token_address)
        whale_activity = await self.onchain_detector.detect_whale_movement(token_address)
        
        decision = await self.decision_engine.calculate_score(
            security=security_score,
            liquidity=liquidity_data,
            momentum=momentum_score,
            wallet=wallet_score,
            social=social_score,
            dev_risk=dev_risk,
            whale=whale_activity
        )
        
        return decision
    
    async def run_loop(self):
        self.running = True
        await self.initialize_database()
        await self.initialize_agents()
        
        asyncio.create_task(self.pair_listener.listen_for_pairs())
        
        print("🚀 Orchestrator running...")
        
        while self.running:
            try:
                new_tokens = self.pair_listener.get_new_tokens()
                
                for token in new_tokens:
                    result = await self.analyze_token(token["address"])
                    
                    if result["action"] == "BUY":
                        await self.paper_trader.execute_buy(token, result["score"])
                        await self.portfolio_allocator.allocate_position(token, result)
                    elif result["action"] == "WATCH":
                        await self.multi_trade_manager.add_watch(token, result["score"])
                
                await self.multi_trade_manager.update_positions()
                await self.compounding_engine.reinvest_profits()
                await self.portfolio_allocator.rebalance()
                
                await asyncio.sleep(10)
                
            except Exception as e:
                print(f"⚠️ Loop error: {e}")
                await asyncio.sleep(5)
    
    async def stop(self):
        self.running = False
        if self.db:
            await self.db.close()
        print("🛑 Orchestrator stopped")

async def main():
    orchestrator = OrchestratorElite()
    try:
        await orchestrator.run_loop()
    except KeyboardInterrupt:
        await orchestrator.stop()

if __name__ == "__main__":
    asyncio.run(main())
