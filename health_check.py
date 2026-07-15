#!/usr/bin/env python3
"""Health check script for Supabase connectivity - run before deployment"""

import asyncpg
import os
import sys
import asyncio
from dotenv import load_dotenv

load_dotenv()

async def verify_supabase():
    """Pre-flight check for deployment"""
    dsn = os.getenv("SUPABASE_DSN")
    host = os.getenv("SUPABASE_HOST")
    port = os.getenv("SUPABASE_PORT", "5432")
    user = os.getenv("SUPABASE_USER")
    password = os.getenv("SUPABASE_PASSWORD")
    database = os.getenv("SUPABASE_DB")
    
    print("🔍 Testing Supabase connectivity...")
    
    if not any([dsn, (host and user and password and database)]):
        print("❌ ERROR: Insufficient environment variables")
        print("   Either set SUPABASE_DSN or all of:")
        print("   SUPABASE_HOST, SUPABASE_PORT, SUPABASE_USER, SUPABASE_PASSWORD, SUPABASE_DB")
        return False
    
    try:
        if dsn:
            conn = await asyncpg.connect(dsn)
        else:
            conn = await asyncpg.connect(
                host=host,
                port=port,
                user=user,
                password=password,
                database=database
            )
        
        result = await conn.fetch("SELECT 1 as test")
        await conn.close()
        
        print("✅ Supabase connection verified")
        print(f"   Database: {database or 'from DSN'}")
        print(f"   Host: {host or 'from DSN'}")
        return True
        
    except Exception as e:
        print(f"❌ Supabase connection failed: {e}")
        print("\n🔧 Troubleshooting:")
        print("   1. Check your .env file has correct credentials")
        print("   2. Verify Supabase project is active")
        print("   3. Check network/firewall allows outbound port 5432")
        return False

if __name__ == "__main__":
    result = asyncio.run(verify_supabase())
    sys.exit(0 if result else 1)
