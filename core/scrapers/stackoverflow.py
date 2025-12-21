import requests
import html
from datetime import datetime, timedelta

class StackOverflowScraper:
    BASE_URL = "https://api.stackexchange.com/2.3"
    
    def search_unanswered(self, tags=None, min_views=50, days_back=90):
        if tags is None:
            tags = ['networking', 'cisco', 'linux', 'automation', 'docker', 'django', 'python', 'kubernetes']
            
        # Calculate date range
        from_date = int((datetime.now() - timedelta(days=days_back)).timestamp())
        
        params = {
            'order': 'desc',
            'sort': 'votes', # Sort by votes (score)
            'site': 'stackoverflow',
            'tagged': ';'.join(tags),
            'fromdate': from_date,
            'accepted': 'False', # No accepted answer
            'pagesize': 30
        }
        
        try:
            # Use search/advanced which supports 'accepted'
            response = requests.get(f"{self.BASE_URL}/search/advanced", params=params)
            response.raise_for_status()
            data = response.json()
            
            problems = []
            for item in data.get('items', []):
                # Filter by views manually
                if item['view_count'] < min_views:
                    continue
                
                # Double check accepted answer status
                if item.get('is_answered') and item.get('accepted_answer_id'):
                    continue

                # Strict "No Answers" check if we want true voids
                if item.get('answer_count') > 0:
                    # For now we skip, as we want "Low Supply" (underserved)
                    # Use a threshold? Maybe allow 1 answer if it's not accepted?
                    # For strict "High-Demand Low-Supply", 0 answers is best.
                    pass

                    
                problem = {
                    'source': 'stackoverflow',
                    'title': html.unescape(item['title']),
                    'url': item['link'],
                    'description': '', # SO API snippet is too short, we'd need a separate call for body
                    'views': item['view_count'],
                    'score': item['score'],
                    'answer_count': item['answer_count'],
                    'age_days': (datetime.now() - datetime.fromtimestamp(item['creation_date'])).days,
                    'tags': item['tags'],
                    'external_id': str(item['question_id'])
                }
                problems.append(problem)
                
            return problems
            
        except Exception as e:
            print(f"StackOverflow Scrape Error: {e}")
            return []
