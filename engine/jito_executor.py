import os

class JitoExecutor:
    def __init__(self):
        self.rpc_endpoint = os.getenv("SOLANA_RPC_ENDPOINT")
