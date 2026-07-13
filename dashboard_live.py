# dashboard_live.py
import streamlit as st, asyncio, asyncpg, os, pandas as pd, plotly.express as px
from dotenv import load_dotenv
load_dotenv()

st.set_page_config(page_title="🚀 Meme Scanner Elite", layout="wide")
st.title("🚀 Meme Scanner Elite - Live Dashboard")

@st.cache_resource
def get_db():
    return asyncpg.connect(
            host=os.getenv('SUPABASE_HOST'),
                    database=os.getenv('SUPABASE_DB'),
                            user=os.getenv('SUPABASE_USER'),
                                    password=os.getenv('SUPABASE_PASSWORD'),
                                            port=5432
                                                )

                                                async def get_metrics():
                                                    conn = await get_db()
                                                        total_tokens = await conn.fetchval("SELECT COUNT(*) FROM tokens")
                                                            act_today = await conn.fetchval("SELECT COUNT(*) FROM combined_scores WHERE decision='ACT' AND timestamp > NOW() - INTERVAL '24 hours'")
                                                                pnl = await conn.fetchval("SELECT COALESCE(SUM(profit_loss),0) FROM paper_trades WHERE exit_time IS NOT NULL")
                                                                    win_rate = await conn.fetchval("""
                                                                            SELECT COALESCE(
                                                                                        (SELECT COUNT(*)::float FROM paper_trades WHERE win=true) /
                                                                                                    NULLIF((SELECT COUNT(*) FROM paper_trades WHERE win IS NOT NULL),0), 0
                                                                                                            )
                                                                                                                """)
                                                                                                                    active = await conn.fetchval("SELECT COUNT(*) FROM paper_trades WHERE exit_time IS NULL")
                                                                                                                        return total_tokens, act_today, pnl, win_rate, active

                                                                                                                        metrics = asyncio.run(get_metrics())
                                                                                                                        col1, col2, col3, col4, col5 = st.columns(5)
                                                                                                                        col1.metric("Total Tokens", f"{metrics[0]:,}")
                                                                                                                        col2.metric("ACT Signals Today", metrics[1])
                                                                                                                        col3.metric("Paper PnL", f"${metrics[2]:.2f}")
                                                                                                                        col4.metric("Win Rate", f"{metrics[3]*100:.1f}%")
                                                                                                                        col5.metric("Active Positions", metrics[4])

                                                                                                                        async def get_signals():
                                                                                                                            conn = await get_db()
                                                                                                                                rows = await conn.fetch("""
                                                                                                                                        SELECT t.symbol, t.mint, c.opportunity_score, c.confidence_score, c.timestamp, c.position_size
                                                                                                                                                FROM combined_scores c JOIN tokens t ON t.id = c.token_id
                                                                                                                                                        WHERE c.decision='ACT' ORDER BY c.timestamp DESC LIMIT 20
                                                                                                                                                            """)
                                                                                                                                                                return rows

                                                                                                                                                                signals = asyncio.run(get_signals())
                                                                                                                                                                if signals:
                                                                                                                                                                    df = pd.DataFrame(signals)
                                                                                                                                                                        st.dataframe(df)
                                                                                                                                                                            fig = px.bar(df, x='symbol', y='opportunity_score', title='ACT Signal Scores', color='opportunity_score')
                                                                                                                                                                                st.plotly_chart(fig, use_container_width=True)

                                                                                                                                                                                async def get_perf():
                                                                                                                                                                                    conn = await get_db()
                                                                                                                                                                                        rows = await conn.fetch("""
                                                                                                                                                                                                SELECT DATE(exit_time) as date, SUM(profit_loss) as daily_pnl
                                                                                                                                                                                                        FROM paper_trades WHERE exit_time IS NOT NULL
                                                                                                                                                                                                                GROUP BY DATE(exit_time) ORDER BY date DESC LIMIT 30
                                                                                                                                                                                                                    """)
                                                                                                                                                                                                                        return rows

                                                                                                                                                                                                                        perf = asyncio.run(get_perf())
                                                                                                                                                                                                                        if perf:
                                                                                                                                                                                                                            df_perf = pd.DataFrame(perf)
                                                                                                                                                                                                                                df_perf['cumulative'] = df_perf['daily_pnl'].cumsum()
                                                                                                                                                                                                                                    fig = px.line(df_perf, x='date', y='cumulative', title='Cumulative Paper PnL (Last 30 Days)')
                                                                                                                                                                                                                                        st.plotly_chart(fig, use_container_width=True)