import asyncpg
import asyncio
import os
from typing import Optional

class SupabaseConnector:
    """Connection manager for Supabase with retry logic"""
    
    def __init__(self):
        self.pool: Optional[asyncpg.Pool] = None
        self.host = os.getenv("SUPABASE_HOST")
        self.port = os.getenv("SUPABASE_PORT", "5432")
        self.user = os.getenv("SUPABASE_USER")
        self.password = os.getenv("SUPABASE_PASSWORD")
        self.database = os.getenv("SUPABASE_DB")
        self.dsn = os.getenv("SUPABASE_DSN")
        
    async def initialize(self):
        """Initialize connection pool with retry mechanism"""
        max_retries = 5
        retry_delay = 2
        
        for attempt in range(max_retries):
            try:
                if self.dsn:
                    self.pool = await asyncpg.create_pool(
                        self.dsn,
                        min_size=1,
                        max_size=5,
                        timeout=30.0,
                        command_timeout=30.0
                    )
                else:
                    self.pool = await asyncpg.create_pool(
                        host=self.host,
                        port=self.port,
                        user=self.user,
                        password=self.password,
                        database=self.database,
                        min_size=1,
                        max_size=5,
                        timeout=30.0,
                        command_timeout=30.0
                    )
                
                async with self.pool.acquire() as conn:
                    await conn.execute("SELECT 1")
                
                print(f"✅ Supabase connected successfully")
                return True
                
            except Exception as e:
                print(f"⚠️ Connection attempt {attempt + 1}/{max_retries} failed: {e}")
                if attempt == max_retries - 1:
                    raise RuntimeError(f"Failed to connect after {max_retries} attempts: {e}")
                await asyncio.sleep(retry_delay * (attempt + 1))
        
        return False
    
    async def get_pool(self):
        """Return the connection pool"""
        if not self.pool:
            await self.initialize()
        return self.pool
    
    async def close(self):
        """Close the connection pool"""
        if self.pool:
            await self.pool.close()
            print("✅ Database pool closed")
