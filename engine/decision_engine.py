from typing import Dict

class DecisionEngine:
    def __init__(self):
        self.weights = {
            "security": 0.25,
            "liquidity": 0.20,
            "momentum": 0.15,
            "wallet": 0.15,
            "social": 0.10,
            "dev_risk": 0.10,
            "whale": 0.05
        }
    
    async def calculate_score(self, security, liquidity, momentum, wallet, social, dev_risk, whale) -> Dict:
        security_score = security.get("score", 0)
        liquidity_score = liquidity.get("score", 0)
        momentum_score = momentum.get("score", 0)
        wallet_score = wallet.get("score", 0)
        social_score = social.get("score", 0)
        dev_risk_score = 100 - dev_risk.get("risk_score", 0)
        whale_score = min(100, whale.get("whale_buys", 0) * 25)
        
        total_score = (
            security_score * self.weights["security"] +
            liquidity_score * self.weights["liquidity"] +
            momentum_score * self.weights["momentum"] +
            wallet_score * self.weights["wallet"] +
            social_score * self.weights["social"] +
            dev_risk_score * self.weights["dev_risk"] +
            whale_score * self.weights["whale"]
        )
        
        if total_score >= 75:
            action = "BUY"
        elif total_score >= 50:
            action = "WATCH"
        else:
            action = "REJECT"
        
        return {
            "score": total_score,
            "action": action,
            "confidence": 0.8 if action == "BUY" else 0.5,
            "components": {
                "security": security_score,
                "liquidity": liquidity_score,
                "momentum": momentum_score,
                "wallet": wallet_score,
                "social": social_score,
                "dev_risk": dev_risk_score,
                "whale": whale_score
            }
        }
