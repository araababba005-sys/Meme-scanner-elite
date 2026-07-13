import asyncpg

async def test_connection():
    try:
            conn = await asyncpg.connect(
                        host="aws-0-us-east-1.pooler.supabase.com",
                                    database="postgres",
                                                user="ayafnaesthtbpvvwkxml",
                                                            password="MemeScanner2026!",
                                                                        port=5432
                                                                                )
                                                                                        print("✅ CONNECTION SUCCESSFUL!")
                                                                                                await conn.close()
                                                                                                    except Exception as e:
                                                                                                            print(f"❌ Connection failed: {e}")

                                                                                                            import asyncio
                                                                                                            asyncio.run(test_connection())