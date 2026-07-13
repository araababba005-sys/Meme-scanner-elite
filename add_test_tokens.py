import asyncpg
import random

async def add_tokens():
    conn = await asyncpg.connect(
        host="aws-0-us-east-1.pooler.supabase.com",
        database="postgres",
        user="ayafnaesthtbpvvwkxml",
        password="MemeScanner2026!",
        port=5432
    )

    tokens = [
        {'mint': 'test1', 'symbol': 'DOGE', 'name': 'Doge'},
        {'mint': 'test2', 'symbol': 'SHIB', 'name': 'Shiba'},
        {'mint': 'test3', 'symbol': 'PEPE', 'name': 'Pepe'},
        {'mint': 'test4', 'symbol': 'WIF', 'name': 'Wif'},
        {'mint': 'test5', 'symbol': 'BONK', 'name': 'Bonk'},
    ]

    for t in tokens:
        await conn.execute("""
            INSERT INTO tokens (mint, symbol, name, created_at, detected_at)
            VALUES ($1, $2, $3, NOW(), NOW())
            ON CONFLICT (mint) DO NOTHING
        """, t['mint'], t['symbol'], t['name'])

        for i in range(random.randint(5, 20)):
            await conn.execute("""
                INSERT INTO transactions (token_id, wallet, amount, is_buy, timestamp)
                SELECT id, 'wallet_' || floor(random() * 1000)::text, random() * 100, random() > 0.3, NOW() - (random() * INTERVAL '5 minutes')
                FROM tokens
                WHERE mint = $1
            """, t['mint'])

        print(f"✅ Added {t['symbol']}")

    await conn.close()
    print("🎉 All test tokens added!")

import asyncio
asyncio.run(add_tokens())
