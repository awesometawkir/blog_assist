from core.scrapers.stackoverflow import StackOverflowScraper
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'TrendSurfer.settings')
django.setup()

def test_scraper():
    print("Testing StackOverflow Scraper with OPEN filters...")
    scraper = StackOverflowScraper()
    # Try just 'python', 1 year back, 0 views min
    problems = scraper.search_unanswered(tags=['python'], min_views=0, days_back=365) 
    print(f"Found {len(problems)} problems.")
    for p in problems[:3]:
        print(f"- {p['title']} ({p['views']} views)")

if __name__ == "__main__":
    test_scraper()
