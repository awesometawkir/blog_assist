import logging
from pytrends.request import TrendReq
from datetime import datetime
import pandas as pd
import time
import random

logger = logging.getLogger(__name__)

class GoogleTrendValidator:
    def __init__(self, hl='en-US', tz=360):
        # hl = host language, tz = timezone offset
        self.pytrends = TrendReq(hl=hl, tz=tz)
        
    def validate_trend(self, keyword, timeframe='today 3-m', geo=''):
        """
        Validates a keyword's trendiness.
        Returns a dict with: 'average_interest', 'is_rising', 'trend_slope'
        """
        try:
            # Sleep to avoid rate limiting
            time.sleep(random.uniform(2, 5))
            
            self.pytrends.build_payload([keyword], cat=0, timeframe=timeframe, geo=geo)
            
            # get interest over time
            data = self.pytrends.interest_over_time()
            
            if data.empty:
                return {
                    'keyword': keyword,
                    'average_interest': 0,
                    'is_rising': False,
                    'trend_slope': 0,
                    'msg': "Insufficient data"
                }

            # Calculate simple metrics
            avg_interest = data[keyword].mean()
            
            # Simple slope (last 3 points vs first 3 points)
            if len(data) > 6:
                recent = data[keyword].tail(3).mean()
                start = data[keyword].head(3).mean()
                slope = recent - start
                is_rising = slope > 10 # Arbitrary threshold
            else:
                slope = 0
                is_rising = False

            return {
                'keyword': keyword,
                'average_interest': round(avg_interest, 2),
                'is_rising': is_rising,
                'trend_slope': round(slope, 2),
                'last_value': int(data[keyword].iloc[-1])
            }
            
        except Exception as e:
            logger.error(f"Google Trends implementation error for {keyword}: {e}")
            # Fallback for when Pytrends fails (common due to Google throttling)
            return None

    def get_related_queries(self, keyword):
        """
        Identifies rising related queries (Breakout topics).
        """
        try:
            time.sleep(random.uniform(2, 5))
            self.pytrends.build_payload([keyword])
            related = self.pytrends.related_queries()
            
            if not related or keyword not in related:
                return []
                
            rising = related[keyword].get('rising')
            if rising is None or rising.empty:
                return []
            
            # Convert to list of dicts
            return rising.head(5).to_dict('records')
            
        except Exception as e:
            logger.error(f"Related queries fetch error: {e}")
            return []
