import requests
import logging
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)

class GitHubScraper:
    BASE_URL = "https://api.github.com/search"
    
    def __init__(self, token=None):
        self.headers = {"Accept": "application/vnd.github.v3+json"}
        if token:
            self.headers["Authorization"] = f"token {token}"

    def search_trending_repos(self, query="topic:networking", sort="stars", order="desc", limit=10):
        """
        Finds trending repositories to see what people are building.
        """
        url = f"{self.BASE_URL}/repositories"
        params = {
            "q": query,
            "sort": sort,
            "order": order,
            "per_page": limit
        }
        
        try:
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            if response.status_code != 200:
                logger.error(f"GitHub Repo Search Error: {response.status_code}")
                return []
                
            items = response.json().get('items', [])
            results = []
            for item in items:
                results.append({
                    'name': item.get('full_name'),
                    'url': item.get('html_url'),
                    'description': item.get('description'),
                    'stars': item.get('stargazers_count'),
                    'updated_at': item.get('updated_at'),
                    'language': item.get('language')
                })
            return results
        except Exception as e:
            logger.error(f"GitHub Scraper Error: {e}")
            return []

    def search_issues(self, query="is:issue is:open", limit=10):
        """
        Finds open issues. Useful for finding bugs/pain points.
        Query examples: "is:issue is:open label:bug language:python"
        """
        url = f"{self.BASE_URL}/issues"
        params = {
            "q": query,
            "sort": "updated",
            "order": "desc",
            "per_page": limit
        }
        
        try:
            response = requests.get(url, headers=self.headers, params=params, timeout=10)
            if response.status_code != 200:
                logger.error(f"GitHub Issue Search Error: {response.status_code}")
                return []
                
            items = response.json().get('items', [])
            issues = []
            for item in items:
                issues.append({
                    'title': item.get('title'),
                    'url': item.get('html_url'),
                    'state': item.get('state'),
                    'comments': item.get('comments'),
                    'created_at': item.get('created_at'),
                    'body': item.get('body', '')[:500] if item.get('body') else ""
                })
            return issues
        except Exception as e:
            logger.error(f"GitHub Issue Search Error: {e}")
            return []
