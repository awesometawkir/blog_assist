from django.core.management.base import BaseCommand
from core.models import NicheOpportunity, MonitoringSource
from core.scrapers.reddit import RedditScraper
from core.scrapers.stackoverflow import StackOverflowScraper
from core.scrapers.github import GitHubScraper
from core.scrapers.bd_market import BangladeshMarketScanner
from core.services.trends_validator import GoogleTrendValidator
from core.ai.generator import ContentGenerator
import logging
import time

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Runs all scrapers to find and analyze high-potential niches'

    def handle(self, *args, **options):
        self.stdout.write("Starting Intra-Agent Intelligence Cycle...")
        
        # Initialize Services
        reddit = RedditScraper()
        so = StackOverflowScraper()
        gh = GitHubScraper() # Add token if needed
        bd_scanner = BangladeshMarketScanner()
        validator = GoogleTrendValidator()
        generator = ContentGenerator()
        
        # 1. Scrape Reddit for Pain Points
        subreddits = ['networking', 'sysadmin', 'django', 'homelab', 'devops']
        self.stdout.write(f"Scraping subreddits: {subreddits}")
        
        for sub in subreddits:
            posts = reddit.fetch_trends(sub, limit=10)
            for post in posts:
                # Basic filter: Is it a question/problem?
                if '?' in post['title'] or 'help' in post['title'].lower() or 'issue' in post['title'].lower():
                    self.process_opportunity(post['title'], f"Reddit r/{sub}: {post['content'][:200]}", validator, generator, source="reddit")
        
        # 2. Scrape Stack Overflow for "Unanswered High Demand"
        tags = ['networking', 'cisco', 'django', 'python', 'linux']
        self.stdout.write(f"Scraping SO tags: {tags}")
        so_problems = so.search_unanswered(tags=tags)
        
        for prob in so_problems:
            if prob['answer_count'] == 0 and prob['views'] > 50:
                self.process_opportunity(prob['title'], f"StackOverflow Unanswered. Views: {prob['views']}. URL: {prob['url']}", validator, generator, source="stackoverflow")

        # 3. Scrape GitHub for Trending Issues (Emerging Tech)
        self.stdout.write("Scraping GitHub...")
        gh_issues = gh.search_issues("is:issue is:open label:bug")
        for issue in gh_issues:
             if issue['comments'] > 5: # Highly discussed bug
                 self.process_opportunity(issue['title'], f"GitHub Issue: {issue['url']}. Comments: {issue['comments']}", validator, generator, source="github")

        # 4. BD Market Scan
        self.stdout.write("Scanning Bangladesh Market...")
        bd_opps = bd_scanner.scan_opportunities()
        for opp in bd_opps:
            # BD Market is usually validated by local knowledge, but we can check trends
            self.process_opportunity(opp['keyword'], f"BD Market Scan. Vol: {opp['volume']}", validator, generator, source="bd_market")
            
        self.stdout.write(self.style.SUCCESS("Intelligence Cycle Complete."))

    def process_opportunity(self, topic, context, validator, generator, source):
        # 1. Validation (Google Trends)
        self.stdout.write(f"Validating: {topic[:50]}...")
        val_data = validator.validate_trend(topic)
        
        # 2. AI Analysis
        self.stdout.write(f"Analyzing potential for: {topic[:50]}...")
        analysis = generator.analyze_niche_potential(topic, context_data=context, validation_data=val_data)
        
        if not analysis:
            return

        # 3. Save to DB if Tier 1 or Tier 2
        tier = analysis.get('tier', 'tier3')
        # We save everything but prioritize in UI
        
        obj, created = NicheOpportunity.objects.get_or_create(
            topic=topic,
            defaults={
                'tier': tier,
                'search_volume': analysis.get('search_volume_estimate', 0),
                'keyword_difficulty': analysis.get('keyword_difficulty', 0),
                'growth_rate': analysis.get('growth_rate_estimate', 0),
                'analysis_data': analysis,
                'content_angle': analysis.get('recommended_angle', ''),
                'status': 'analyzed'
            }
        )
        if created:
             self.stdout.write(self.style.SUCCESS(f"Found [{tier}] Opportunity: {topic}"))
        else:
             self.stdout.write(f"Skipping duplicate: {topic}")
