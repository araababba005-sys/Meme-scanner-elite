import aiohttp
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SecurityAgent:
    def __init__(self, helius_api_key: str):
        self.helius_api_key = helius_api_key
        self.base_url = "https://api.helius.xyz/v0"

    async def check_token(self, token_mint: str):
        try:
            async with aiohttp.ClientSession() as session:
                url = f"{self.base_url}/tokens/{token_mint}/metadata"
                params = {"api-key": self.helius_api_key}
                async with session.get(url, params=params) as resp:
                    if resp.status != 200:
                        return self._default("API error")
                    data = await resp.json()
                    mint_auth = data.get('mint_authority')
                    freeze_auth = data.get('freeze_authority')
                    is_safe = True
                    notes = []
                    if mint_auth and mint_auth != "None":
                        is_safe = False
                        notes.append("Mint authority active")
                    if freeze_auth and freeze_auth != "None":
                        is_safe = False
                        notes.append("Freeze authority active")
                    score = 100
                    if not is_safe:
                        score = 50
                        if mint_auth and mint_auth != "None":
                            score -= 25
                        if freeze_auth and freeze_auth != "None":
                            score -= 25
                    return {
                        'is_safe': is_safe,
                        'mint_authority': mint_auth,
                        'freeze_authority': freeze_auth,
                        'security_score': max(0, score),
                        'safety_notes': notes
                    }
        except Exception as e:
            logger.error(f"Security error: {e}")
            return self._default(str(e))

    def _default(self, reason):
        return {
            'is_safe': False,
            'mint_authority': 'Unknown',
            'freeze_authority': 'Unknown',
            'security_score': 0,
            'safety_notes': [reason]
        }
