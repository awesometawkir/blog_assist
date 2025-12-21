import requests
from datetime import datetime, timezone
import logging

logger = logging.getLogger(__name__)

class HNScraper:
    BASE_URL = "https://hacker-news.firebaseio.com/v0"

    def fetch_top_stories(self, limit=30):
        try:
            response = requests.get(f"{self.BASE_URL}/topstories.json", timeout=10)
            if response.status_code != 200:
                logger.error(f"Failed to fetch HN top stories: {response.status_code}")
                return []
            
            story_ids = response.json()[:limit]
            stories = []
            
            for sid in story_ids:
                story_resp = requests.get(f"{self.BASE_URL}/item/{sid}.json", timeout=5)
                if story_resp.status_code == 200:
                    stories.append(story_resp.json())
            
            return stories
        except Exception as e:
            logger.error(f"Error scraping HN: {e}")
            return []

    def get_trends(self):
        """
        Returns a list of dicts with: title, url, score, time (timestamp), comments
        """
        raw_stories = self.fetch_top_stories(limit=30)
        trends = []
        for s in raw_stories:
            if not s.get('url'):
                continue
            
            trends.append({
                'title': s.get('title'),
                'url': s.get('url'),
                'score': s.get('score', 0),
                'created_utc': s.get('time'),
                'source': 'hn'
            })
        return trends
