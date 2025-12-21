import requests
import logging
from django.conf import settings
import time

logger = logging.getLogger(__name__)

class RedditScraper:
    def __init__(self):
        # No credentials needed for public JSON endpoints
        self.user_agent = getattr(settings, 'REDDIT_USER_AGENT', 'TrendSurfer/0.1')

    def fetch_trends(self, subreddit_name, limit=20):
        # Clean the input
        clean_name = subreddit_name
        if 'reddit.com/r/' in clean_name:
            clean_name = clean_name.split('reddit.com/r/')[-1].split('/')[0]
        elif clean_name.startswith('r/'):
            clean_name = clean_name[2:]
        elif clean_name.startswith('/r/'):
            clean_name = clean_name[3:]
        clean_name = clean_name.strip('/')

        url = f"https://www.reddit.com/r/{clean_name}/hot.json?limit={limit}"
        headers = {'User-Agent': self.user_agent}

        try:
            response = requests.get(url, headers=headers, timeout=10)
            if response.status_code != 200:
                logger.error(f"Failed to fetch Reddit r/{clean_name}: Status {response.status_code}")
                return []

            data = response.json()
            children = data.get('data', {}).get('children', [])
            
            trends = []
            for child in children:
                submission = child.get('data', {})
                if submission.get('stickied'):
                    continue
                
                trends.append({
                    'title': submission.get('title'),
                    'url': submission.get('url'),
                    # Use 'ups' or 'score', usually synonymous for public data
                    'score': submission.get('score', 0),
                    'created_utc': submission.get('created_utc'),
                    'source': f"r/{clean_name}",
                    'content': submission.get('selftext', '') # Extract content
                })
            return trends

            return trends

        except Exception as e:
            logger.error(f"Error scraping Reddit r/{clean_name}: {e}")
            return []

    def fetch_comments(self, url, limit=20):
        """
        Fetches top comments from a Reddit post URL for argument mining.
        Returns a list of comment strings.
        """
        try:
            # Convert normal URL to JSON endpoint
            # e.g., https://www.reddit.com/r/.../comments/.../title/ -> .../title.json
            if url.endswith('/'):
                json_url = url[:-1] + ".json"
            else:
                json_url = url + ".json"
                
            headers = {'User-Agent': self.user_agent}
            response = requests.get(json_url, headers=headers, timeout=10)
            
            if response.status_code != 200:
                logger.error(f"Failed to fetch comments for {url}: {response.status_code}")
                return []
                
            data = response.json()
            # Reddit JSON for comments is a list: [post_data, comments_data]
            if len(data) < 2:
                return []
                
            comments_data = data[1].get('data', {}).get('children', [])
            comments = []
            
            for child in comments_data[:limit]:
                body = child.get('data', {}).get('body')
                if body and body != '[deleted]' and body != '[removed]':
                    comments.append(body)
                    
            return comments

        except Exception as e:
            logger.error(f"Error fetching comments for {url}: {e}")
            return []

    def search_posts(self, query, subreddit_name="all", limit=20):
        """
        Searches for posts matching a query using the public JSON API.
        """
        try:
            # Clean subreddit name
            # Clean subreddit name
            clean_name = subreddit_name
            if 'reddit.com/r/' in clean_name:
                clean_name = clean_name.split('reddit.com/r/')[-1].split('/')[0]
            elif clean_name.startswith('r/'):
                clean_name = clean_name[2:]
            
            url = f"https://www.reddit.com/r/{clean_name}/search.json"
            params = {
                'q': query,
                'restrict_sr': 1,
                'limit': limit,
                'sort': 'relevance',
                't': 'year'
            }
            headers = {'User-Agent': self.user_agent}
            
            response = requests.get(url, params=params, headers=headers, timeout=10)
            
            if response.status_code != 200:
                logger.error(f"Search failed for {clean_name}: {response.status_code}")
                return []
                
            data = response.json()
            children = data.get('data', {}).get('children', [])
            posts = []
            
            for child in children:
                post = child.get('data', {})
                if post.get('is_self'): # Text posts only
                    posts.append({
                        'title': post.get('title'),
                        'url': post.get('url'),
                        'score': post.get('score', 0),
                        'created_utc': post.get('created_utc'),
                        'num_comments': post.get('num_comments', 0),
                        'author': str(post.get('author')),
                        'content': post.get('selftext', '')[:2000]
                    })
            return posts
        except Exception as e:
            logger.error(f"Error searching reddit: {e}")
            return []
