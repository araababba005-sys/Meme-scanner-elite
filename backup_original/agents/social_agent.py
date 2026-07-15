import aiohttp
import re
import logging
import random
from datetime import datetime
from collections import defaultdict

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SocialAgent:
    def __init__(self, db_pool, twitter_bearer_token=None):
        self.db_pool = db_pool
        self.twitter_token = twitter_bearer_token

    async def analyze_token(self, token_id, token_symbol, token_name=None):
        try:
            twitter_data = await self._search_twitter_mock(token_symbol)
            telegram_mentions = await self.search_telegram(token_symbol)
            total_mentions = twitter_data.get('total_mentions', 0) + telegram_mentions.get('mention_count', 0)
            if total_mentions == 0:
                return self._default("No social activity")
            vel = (twitter_data.get('mention_velocity', 0) + telegram_mentions.get('message_velocity', 0)) / 2
            inf_score = self._score_influencers(twitter_data.get('tweets', []))
            shill, shill_score = self._detect_shill(twitter_data.get('tweets', []))
            fake = self._detect_fake(twitter_data.get('tweets', []))
            social_score = self._score_social(vel, total_mentions, inf_score, shill_score, fake)
            sentiment = self.analyze_sentiment(twitter_data.get('tweets', []))
            return {
                'token_id': token_id,
                'mention_velocity': vel,
                'total_mentions': total_mentions,
                'influencer_count': twitter_data.get('influencer_count', 0),
                'credibility_weight': inf_score,
                'shill_detected': shill,
                'fake_engagement_flag': fake,
                'social_score': social_score,
                'sentiment_score': sentiment['sentiment_score']
            }
        except Exception as e:
            logger.error(f"Social error: {e}")
            return self._default(str(e))

    async def _search_twitter_mock(self, symbol):
        tweets = []
        for i in range(random.randint(0, 20)):
            tweets.append({
                'author_id': f'user_{i}',
                'followers': random.randint(100, 100000),
                'likes': random.randint(0, 1000),
                'retweets': random.randint(0, 500),
                'text': f"Check out {symbol}",
                'created_at': datetime.now()
            })
        return {
            'mention_velocity': len(tweets)/5,
            'total_mentions': len(tweets),
            'influencer_count': sum(1 for t in tweets if t['followers'] > 10000),
            'tweets': tweets
        }

    async def search_telegram(self, token_symbol):
        groups = ['cryptopump', 'memecoinchat', 'solana_degens']
        mentions = 0
        for group in groups:
            try:
                url = f"https://t.me/s/{group}"
                async with aiohttp.ClientSession() as session:
                    async with session.get(url) as resp:
                        if resp.status == 200:
                            html = await resp.text()
                            if token_symbol in html:
                                mentions += 1
            except:
                pass
        return {'mention_count': mentions, 'message_velocity': mentions/5}

    def _score_influencers(self, tweets):
        if not tweets:
            return 0.0
        total = 0
        for t in tweets:
            followers = t.get('followers', 0)
            likes = t.get('likes', 0)
            retweets = t.get('retweets', 0)
            er = (likes + retweets) / followers if followers > 0 else 0
            if followers > 10000 and er > 0.02:
                total += min(1.0, followers / 100000)
        return min(1.0, total / len(tweets)) if tweets else 0.0

    def _detect_shill(self, tweets):
        if len(tweets) < 3:
            return False, 0.0
        by_minute = defaultdict(list)
        for t in tweets:
            ts = t.get('created_at')
            if ts:
                minute = ts.strftime('%Y-%m-%d %H:%M')
                by_minute[minute].append(t)
        for minute, group in by_minute.items():
            if len(group) >= 3:
                authors = set(t.get('author_id') for t in group)
                if len(authors) >= 3:
                    return True, min(100, len(group) * 20)
        return False, 0.0

    def _detect_fake(self, tweets):
        for t in tweets:
            likes = t.get('likes', 0)
            retweets = t.get('retweets', 0)
            if retweets > 0 and likes > 0 and retweets / likes > 10:
                return True
        return False

    def _score_social(self, vel, total, inf_score, shill_score, fake):
        vel_score = min(100, vel * 10)
        total_score = min(100, total * 0.5)
        inf_score_100 = inf_score * 100
        raw = (vel_score * 0.25 + total_score * 0.25 + inf_score_100 * 0.4)
        raw -= shill_score * 0.5
        if fake:
            raw *= 0.5
        return max(0, min(100, int(raw)))

    def analyze_sentiment(self, tweets):
        if not tweets:
            return {'sentiment_score': 0, 'bullish_count': 0, 'bearish_count': 0}
        bullish = {'moon', 'pump', 'bull', 'up', 'gain', 'profit', 'gem', 'hold', 'buy', 'soon', '🚀', '💎'}
        bearish = {'dump', 'bear', 'down', 'loss', 'sell', 'rug', 'scam', 'red', 'crash', '😱', '💀'}
        b_count = 0
        b2_count = 0
        for t in tweets:
            text = t.get('text', '').lower()
            words = set(re.findall(r'\b\w+\b', text))
            if words & bullish:
                b_count += 1
            if words & bearish:
                b2_count += 1
        total = len(tweets)
        if total == 0:
            return {'sentiment_score': 0, 'bullish_count': 0, 'bearish_count': 0}
        score = ((b_count - b2_count) / total) * 100
        return {'sentiment_score': max(-100, min(100, score)), 'bullish_count': b_count, 'bearish_count': b2_count}

    def _default(self, reason):
        return {
            'mention_velocity': 0,
            'total_mentions': 0,
            'influencer_count': 0,
            'credibility_weight': 0,
            'shill_detected': False,
            'fake_engagement_flag': False,
            'social_score': 0,
            'sentiment_score': 0,
            'error': reason
        }
