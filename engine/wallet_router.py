class WalletRouter:
    def __init__(self, num_wallets=3):
        self.num_wallets = num_wallets

    async def execute_split_buy(self, token_mint, total_amount):
        amount_per = total_amount / self.num_wallets
        return [{'wallet_id': f'wallet_{i+1}', 'amount': amount_per, 'status': 'success'} for i in range(self.num_wallets)]
