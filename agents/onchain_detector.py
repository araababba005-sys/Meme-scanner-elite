from typing import Dict, Any

class OnchainDetector:
    def __init__(self):
        self.whale_wallets = {}
    
    async def detect_whale_movement(self, token_address: str) -> Dict[str, Any]:
        return {
            "whale_buys": 2,
            "whale_sells": 0,
            "net_whale_flow": 150000,
            "new_addresses": 45,
            "fresh_capital_inflow": 25000
        }
