import aiohttp
import os
from typing import Dict, Any

class SecurityAgent:
    def __init__(self, db_pool):
        self.db_pool = db_pool
        self.helius_api_key = os.getenv("HELIUS_API_KEY")
        self.base_url = f"https://api.helius.xyz/v0/token-metadata?apiKey={self.helius_api_key}"
    
    async def check_token(self, token_address: str) -> Dict[str, Any]:
        async with aiohttp.ClientSession() as session:
            try:
                url = f"{self.base_url}&mint={token_address}"
                async with session.get(url) as response:
                    data = await response.json()
                    
                    if not data:
                        return {"score": 0, "reason": "Token not found"}
                    
                    token_info = data[0]
                    mint_authority = token_info.get("mint_authority")
                    freeze_authority = token_info.get("freeze_authority")
                    
                    score = 100
                    reasons = []
                    
                    if mint_authority:
                        score -= 50
                        reasons.append("Mint authority not renounced")
                    
                    if freeze_authority:
                        score -= 30
                        reasons.append("Freeze authority not renounced")
                    
                    if not token_info.get("name"):
                        score -= 10
                        reasons.append("Missing name")
                    
                    if not token_info.get("symbol"):
                        score -= 10
                        reasons.append("Missing symbol")
                    
                    return {
                        "score": max(0, score),
                        "reasons": reasons,
                        "mint_authority": mint_authority,
                        "freeze_authority": freeze_authority,
                        "name": token_info.get("name"),
                        "symbol": token_info.get("symbol")
                    }
                    
            except Exception as e:
                return {"score": 0, "reason": f"Error: {str(e)}"}
