from celery import shared_task
from django.utils import timezone
from django.db.models import Q
from .models import MonitoringSource, Trend, AIConfig, BlogPost
from .ai.generator import ContentGenerator
from .scrapers.hn import HNScraper
from .scrapers.reddit import RedditScraper
from .scrapers.x import XScraper
import logging

logger = logging.getLogger(__name__)

@shared_task
def monitor_sources():
    # Cleanup old trends (Keep 15 days)
    cutoff_date = timezone.now() - timezone.timedelta(days=15)
    deleted_count, _ = Trend.objects.filter(detected_at__lt=cutoff_date).delete()
    if deleted_count > 0:
        logger.info(f"Cleaned up {deleted_count} old trends.")

    sources = MonitoringSource.objects.all()
    logger.info(f"Starting monitor_sources for {sources.count()} sources")
    
    hn_scraper = HNScraper()
    reddit_scraper = RedditScraper()
    x_scraper = XScraper()

    for source in sources:
        trends_data = []
        if source.source_type == 'hn':
            trends_data = hn_scraper.get_trends()
        elif source.source_type == 'reddit':
            trends_data = reddit_scraper.fetch_trends(source.url_or_handle)
        elif source.source_type == 'x':
            trends_data = x_scraper.fetch_trends(source.url_or_handle)
        
        for item in trends_data:
            try:
                process_trend(item, source)
            except Exception as e:
                logger.error(f"Failed to process trend item {item.get('title', 'Unknown')}: {e}")
                # Continue processing other items
                continue

@shared_task
def scan_for_tutorials():
    """
    Scans configured Reddit sources for abandoned 'Part 1' tutorials.
    """
    from .models import TutorialRescue, MonitoringSource
    
    # Get Configured Sources (Reddit Only)
    sources = MonitoringSource.objects.filter(source_type='reddit')
    if not sources.exists():
        # Fallback to default list if no sources configured
        subreddits = ['networking', 'devops', 'homelab', 'django', 'python']
    else:
        subreddits = [s.url_or_handle for s in sources]
        
    scraper = RedditScraper()
    gen = ContentGenerator()
    
    for sub in subreddits:
        # Search for "Part 1"
        logger.info(f"Scanning {sub} for Part 1 tutorials...")
        candidates = scraper.search_posts('title:"Part 1"', subreddit_name=sub, limit=5)
        
        for c in candidates:
            # Skip if already exists
            if TutorialRescue.objects.filter(original_url=c['url']).exists():
                continue
                
            # Quick filter: Needs to be somewhat old to be "abandoned" (e.g. > 1 month? actually lets just grab them for now)
            # Analyze with AI
            analysis = gen.analyze_rescue_candidate(c['title'], c['url'], c['content'])
            
            if analysis:
                opp_score = analysis.get('opportunity_score', 0)
                
                # Only save if it looks like a series (even if low score)
                if analysis.get('is_series', False):
                    TutorialRescue.objects.create(
                        original_title=c['title'],
                        original_url=c['url'],
                        author=c['author'],
                        source_platform=f"Reddit ({sub})",
                        opportunity_score=opp_score,
                        gap_analysis=analysis,
                        status='analyzed'
                    )
                    logger.info(f"Discovered rescue candidate: {c['title']}")

@shared_task
def draft_trend(trend_id):
    try:
        trend = Trend.objects.get(id=trend_id)
        config = AIConfig.objects.filter(is_active=True).first()
        
        if not config:
            logger.warning("No active AI Config found. Skipping draft.")
            return

        generator = ContentGenerator()
        content = generator.generate_blog_draft(trend)
        
        if content:
            BlogPost.objects.create(
                trend=trend,
                topic=trend.title,
                content=content
            )
            trend.status = 'drafted'
            trend.save()
            logger.info(f"Draft created for {trend.title}")
            notify_admin(f"Draft ready for {trend.title}")
            schedule_post(trend)
    except Exception as e:
        logger.error(f"Error drafting trend {trend_id}: {e}")

def notify_admin(message):
    logger.info(f"NOTIFICATION: {message}")

def schedule_post(trend):
    logger.info(f"Scheduling post for {trend.title} (Placeholder)")

def process_trend(item, source):
    # Calculate Velocity
    created_ts = item.get('created_utc')
    score = item.get('score', 0)
    
    if not created_ts:
        return

    now_ts = timezone.now().timestamp()
    elapsed_minutes = (now_ts - created_ts) / 60
    
    if elapsed_minutes < 1:
        elapsed_minutes = 1 # Avoid division by zero
        
    velocity = score / elapsed_minutes
    
    # Save or Update Trend
    trend, created = Trend.objects.update_or_create(
        url=item['url'],
        defaults={
            'title': item['title'],
            'score': score,
            'velocity': velocity,
            'source': source,
        }
    )
    
    # AI Analysis for new items if AI is active - ALWAYS run for better summaries
    should_analyze = created or (trend.status == 'new' and not trend.summary) or not trend.summary

    if should_analyze:
        config = AIConfig.objects.filter(is_active=True).first()
        if config:
            try:
                generator = ContentGenerator()
                # Use 'content' if available, otherwise title
                content_context = item.get('content', '') or item.get('title')

                analysis = generator.analyze_trend(trend.title, content_context, getattr(source, 'name', 'Unknown'))

                if analysis:
                    # Always update summary for better visibility
                    summary = analysis.get('summary', '')
                    if not summary:
                        # Fallback: Generate basic summary from title
                        summary = f"Discussion about {trend.title[:100]}..."

                    trend.summary = summary
                    trend.relevance_score = analysis.get('relevance_score', 0)
                    trend.relevance_reason = analysis.get('relevance_reason', '')
                    trend.is_suggested = analysis.get('is_suggested', False)
                    trend.save()
                    logger.info(f"Analyzed {trend.title}: Score {trend.relevance_score}, Summary: {len(summary)} chars")
                else:
                    # Fallback if AI analysis fails
                    trend.summary = f"Trending discussion: {trend.title[:150]}..."
                    trend.save()
                    logger.warning(f"AI analysis returned empty for {trend.title}, using fallback")
            except Exception as e:
                logger.error(f"Failed to analyze trend {trend.title}: {e}")
                # Always provide SOME summary
                if not trend.summary:
                    trend.summary = f"Community discussion about: {trend.title[:150]}..."
                    trend.save()
        else:
            # No AI config - still provide basic summary
            if not trend.summary:
                trend.summary = f"Trending topic: {trend.title[:150]}. Configure AI to get detailed analysis."
                trend.save()
                logger.info(f"Added fallback summary for {trend.title}")
    
    # Controversy Detection Logic
    # Regex for "vs", "versus" case-insensitive
    import re
    vs_pattern = re.compile(r'\b(vs\.?|versus|compare|difference)\b', re.IGNORECASE)
    
    if vs_pattern.search(trend.title) and not trend.is_controversy:
        logger.info(f"Potential Controversy Detected: {trend.title}")
        
        # Fetch Comments
        comments = []
        if trend.source and trend.source.source_type == 'reddit':
            scraper = RedditScraper()
            comments = scraper.fetch_comments(trend.url)
            
        if comments:
            config = AIConfig.objects.filter(is_active=True).first()
            if config:
                generator = ContentGenerator()
                analysis_data = generator.analyze_controversy(trend.title, comments)
                
                if analysis_data and analysis_data.get('is_controversy') and analysis_data.get('heat_score', 0) >= 5:
                    trend.is_controversy = True
                    trend.analysis_data = analysis_data
                    trend.save()
                    logger.info(f"Confirmed Controversy: {trend.title} (Heat: {analysis_data.get('heat_score')})")

    # Threshold Logic
    if velocity > 2.0 and trend.status == 'new':
        # Removed auto-draft for now to prefer manual approval based on AI score
        # draft_trend.delay(trend.id)
        pass
    
    logger.info(f"Processed {trend} - Velocity: {velocity}")

@shared_task
def scan_problems(**kwargs):
    """
    2025/2026 Enhanced: Scans StackOverflow, Reddit, and GitHub for high-value technical problems.
    """
    from .models import TechnicalProblem
    from .scrapers.stackoverflow import StackOverflowScraper
    from .scrapers.reddit import RedditScraper
    from .scrapers.github import GitHubScraper
    from datetime import datetime, timedelta

    total_new = 0
    sources_scanned = []

    # Check for cancellation
    if kwargs.get('cancel_event') and kwargs['cancel_event'].is_set():
        print("Scan cancelled before start.")
        return "Cancelled"
    
    cancel_event = kwargs.get('cancel_event')

    # === 1. STACKOVERFLOW SCAN ===
    try:
        print("[1/3] Scanning StackOverflow for unsolved problems...")
        scraper = StackOverflowScraper()
        tags = ['networking', 'cisco', 'linux', 'automation', 'docker', 'django', 'python', 'kubernetes']
        so_count = 0

        for tag in tags:
            if cancel_event and cancel_event.is_set(): return "Cancelled"
            print(f"  - Scanning tag: {tag}...")
            problems = scraper.search_unanswered(tags=[tag], min_views=10, days_back=365)

            for p_data in problems:
                try:
                    if TechnicalProblem.objects.filter(url=p_data['url']).exists():
                        continue

                    priority = 'medium'
                    if p_data['views'] > 1000:
                        priority = 'high'
                    elif p_data['views'] < 100:
                         priority = 'low'

                    TechnicalProblem.objects.create(
                        source=p_data['source'],
                        title=p_data['title'],
                        url=p_data['url'],
                        description=p_data['description'],
                        views=p_data['views'],
                        score=p_data['score'],
                        answer_count=p_data['answer_count'],
                        age_days=p_data['age_days'],
                        tags=p_data['tags'],
                        priority=priority,
                        status='new'
                    )
                    so_count += 1
                    total_new += 1
                except Exception as e:
                    print(f"  - Error saving SO problem: {e}")
            
            if cancel_event and cancel_event.is_set(): return "Cancelled"

        print(f"  - StackOverflow: Found {so_count} new problems")
        sources_scanned.append(f"StackOverflow ({so_count})")
    except Exception as e:
        print(f"  - StackOverflow scan failed: {e}")
        sources_scanned.append("StackOverflow (failed)")

    # === 2. REDDIT SCAN ===
    try:
        print("[2/3] Scanning Reddit for technical problems...")
        reddit = RedditScraper()
        subreddits = ['sysadmin', 'networking', 'homelab', 'devops', 'linuxadmin', 'docker']
        problem_keywords = ['help', 'issue', 'problem', 'error', 'not working', 'troubleshooting']
        reddit_count = 0

        for subreddit in subreddits:
            if cancel_event and cancel_event.is_set(): return "Cancelled"
            print(f"  - Scanning r/{subreddit}...")
            for keyword in problem_keywords[:3]:  # Limit to top 3 keywords per subreddit
                if cancel_event and cancel_event.is_set(): return "Cancelled"
                try:
                    posts = reddit.search_posts(keyword, subreddit, limit=10)

                    for post in posts:
                        try:
                            # Build Reddit permalink
                            post_url = post.get('url', '')
                            if not post_url.startswith('http'):
                                continue

                            if TechnicalProblem.objects.filter(url=post_url).exists():
                                continue

                            # Calculate age
                            created_utc = post.get('created_utc', 0)
                            age_days = int((datetime.now().timestamp() - created_utc) / 86400) if created_utc else 0

                            # Priority based on score and comments
                            score = post.get('score', 0)
                            num_comments = post.get('num_comments', 0)
                            priority = 'low'
                            if score > 50 or num_comments > 20:
                                priority = 'high'
                            elif score > 10 or num_comments > 5:
                                priority = 'medium'

                            TechnicalProblem.objects.create(
                                source='reddit',
                                title=post.get('title', '')[:500],
                                url=post_url,
                                description=post.get('content', '')[:1000],
                                views=0,  # Reddit doesn't expose views
                                score=score,
                                answer_count=num_comments,
                                age_days=age_days,
                                tags=[subreddit, keyword],
                                priority=priority,
                                status='new'
                            )
                            reddit_count += 1
                            total_new += 1
                        except Exception as e:
                            continue
                except Exception as e:
                    continue

        print(f"  - Reddit: Found {reddit_count} new problems")
        sources_scanned.append(f"Reddit ({reddit_count})")
    except Exception as e:
        print(f"  - Reddit scan failed: {e}")
        sources_scanned.append("Reddit (failed)")

    # === 3. GITHUB SCAN ===
    try:
        print("[3/3] Scanning GitHub Issues for technical problems...")
        github = GitHubScraper()
        search_queries = [
            'is:issue is:open label:bug language:python',
            'is:issue is:open label:bug language:go',
            'is:issue is:open label:help-wanted networking',
            'is:issue is:open label:bug docker',
            'is:issue is:open label:bug kubernetes'
        ]
        github_count = 0

        for query in search_queries:
            print(f"  - Searching: {query[:50]}...")
            try:
                issues = github.search_issues(query, limit=15)

                for issue in issues:
                    try:
                        issue_url = issue.get('url', '')
                        if TechnicalProblem.objects.filter(url=issue_url).exists():
                            continue

                        # Calculate age
                        created_at = issue.get('created_at', '')
                        age_days = 0
                        if created_at:
                            try:
                                created_dt = datetime.fromisoformat(created_at.replace('Z', '+00:00'))
                                age_days = (datetime.now(created_dt.tzinfo) - created_dt).days
                            except:
                                age_days = 0

                        # Priority based on comments
                        comments = issue.get('comments', 0)
                        priority = 'low'
                        if comments > 10:
                            priority = 'high'
                        elif comments > 3:
                            priority = 'medium'

                        TechnicalProblem.objects.create(
                            source='github',
                            title=issue.get('title', '')[:500],
                            url=issue_url,
                            description=issue.get('body', '')[:1000],
                            views=0,  # GitHub doesn't expose views
                            score=comments,
                            answer_count=comments,
                            age_days=age_days,
                            tags=['github', 'issue'],
                            priority=priority,
                            status='new'
                        )
                        github_count += 1
                        total_new += 1
                    except Exception as e:
                        continue
            except Exception as e:
                continue

        print(f"  - GitHub: Found {github_count} new problems")
        sources_scanned.append(f"GitHub ({github_count})")
    except Exception as e:
        print(f"  - GitHub scan failed: {e}")
        sources_scanned.append("GitHub (failed)")

    # Final summary
    summary = f"Multi-Platform Scan Complete! Found {total_new} new problems across: {', '.join(sources_scanned)}"
    print(f"\n{summary}")
    return summary

@shared_task
def scan_bd_market(**kwargs):
    """
    Generates high-value Bangladesh Tech opportunities.
    """
    from .models import BDTechOpportunity
    from .scrapers.bd_market import BangladeshMarketScanner
    
    scanner = BangladeshMarketScanner()
    # Note: scanner.scan_opportunities might be blocking and not support cancellation internally
    # For now, we just check before starting. To make it truly cancellable, we'd need to push it into the scanner.
    if kwargs.get('cancel_event') and kwargs['cancel_event'].is_set():
        return "Cancelled"
        
    opportunities = scanner.scan_opportunities()
    
    new_count = 0
    for opp in opportunities:
        if kwargs.get('cancel_event') and kwargs['cancel_event'].is_set():
            return "Cancelled during save"
        obj, created = BDTechOpportunity.objects.get_or_create(
            keyword=opp['keyword'],
            defaults={
                'search_volume': opp['volume'],
                'competition_score': opp['competition']
            }
        )
        if created:
            new_count += 1
            
    return f"Market Scan Complete. Found {new_count} new opportunities."

@shared_task
def generate_dominance_post(opp_id):
    """
    Generates bilingual content for a BD opportunity.
    """
    from .models import BDTechOpportunity, AIConfig
    from .ai.generator import ContentGenerator
    
    try:
        opp = BDTechOpportunity.objects.get(id=opp_id)
        config = AIConfig.objects.filter(is_active=True).first()
        
        if not config:
            return "No Active AI Config"
            
        gen = ContentGenerator()
        content = gen.generate_bilingual_post(opp)
        
        if content:
            opp.content_draft = content
            opp.status = 'drafted'
            opp.save()
            return f"Draft generated for {opp.keyword}"
        return "Generation Failed"
    except Exception as e:
        return str(e)

@shared_task
def analyze_skyscraper_target(target_id):
    from .models import SkyscraperTarget, AIConfig
    from .ai.generator import ContentGenerator
    import json
    
    try:
        target = SkyscraperTarget.objects.get(id=target_id)
        target.status = 'analyzing'
        target.save()
        
        config = AIConfig.objects.filter(is_active=True).first()
        if not config: return "No AI Config"
        
        gen = ContentGenerator()
        analysis_json = gen.analyze_competitor_gaps(target.keyword, target.competitor_url)
        
        if analysis_json:
            target.gap_analysis = json.loads(analysis_json)
            target.opportunity_score = target.gap_analysis.get('opportunity_score', 0)
            target.status = 'gap_identified'
            target.save()
            return f"Analysis complete for {target.keyword}"
        return "Analysis Failed"
    except Exception as e:
        return str(e)

@shared_task
def generate_skyscraper_content(target_id):
    from .models import SkyscraperTarget, AIConfig
    from .ai.generator import ContentGenerator
    
    try:
        target = SkyscraperTarget.objects.get(id=target_id)
        target.status = 'drafting'
        target.save()
        
        config = AIConfig.objects.filter(is_active=True).first()
        if not config: return "No AI Config"
        
        gen = ContentGenerator()
        content = gen.generate_skyscraper_draft(target, target.gap_analysis)
        
        if content:
            target.draft_content = content
            target.status = 'completed'
            target.save()
            return f"Skyscraper drafted for {target.keyword}"
        return "Generation Failed"
    except Exception as e:
        return str(e)

@shared_task
def generate_dominance_post(opp_id):
    """
    Generates and saves the bilingual content for an opportunity.
    """
    from .models import BDTechOpportunity, BlogPost
    
    try:
        opp = BDTechOpportunity.objects.get(id=opp_id)
        config = AIConfig.objects.filter(is_active=True).first()
        
        if not config:
            return "No AI Config"
            
        generator = ContentGenerator()
        content = generator.generate_bilingual_post(opp)
        
        if content:
            opp.content_draft = content
            opp.status = 'drafted'
            opp.save()
            return f"Draft generated for {opp.keyword}"
            
    except Exception as e:
        logger.error(f"Dominance Gen Error: {e}")
        return str(e)

@shared_task
def scan_for_stale_content(**kwargs):
    """
    Agent 6: Identifies blog posts > 90 days old and runs an audit.
    """
    from .models import BlogPost, ContentAudit, AIConfig
    from .ai.generator import ContentGenerator
    import json
    
    # Threshold: Updated more than 90 days ago (or created if never updated)
    cutoff = timezone.now() - timezone.timedelta(days=90)
    
    # Find candidates (exclude if already audited recently)
    stale_posts = BlogPost.objects.filter(
        Q(last_refreshed_at__lt=cutoff) |
        Q(last_refreshed_at__isnull=True, created_at__lt=cutoff)
    )[:5] # Limit to 5 per run
    
    config = AIConfig.objects.filter(is_active=True).first()
    if not config or not stale_posts: return "Nothing to audit"
    
    gen = ContentGenerator()
    count = 0
    
    cancel_event = kwargs.get('cancel_event')
    
    for post in stale_posts:
        if cancel_event and cancel_event.is_set(): return "Cancelled"
        
        # Check if pending audit exists
        if ContentAudit.objects.filter(post=post, status='pending').exists():
            continue
            
        logger.info(f"Auditing Stale Post: {post.topic}")
        audit_json = gen.audit_content_freshness(post.content)
        
        if audit_json:
            try:
                data = json.loads(audit_json)
                ContentAudit.objects.create(
                    post=post,
                    issues_found=data.get('issues', []),
                    suggested_updates=data.get('suggested_actions', ''),
                    status='pending'
                )
                
                # Update Score
                post.freshness_score = data.get('freshness_score', 50)
                post.save()
                count += 1
            except:
                continue
                
    return f"Audited {count} posts for freshness."

@shared_task
def generate_refresh_draft(audit_id):
    from .models import ContentAudit, AIConfig
    from .ai.generator import ContentGenerator
    
    audit = ContentAudit.objects.get(id=audit_id)
    config = AIConfig.objects.filter(is_active=True).first()
    if not config: return
    
    gen = ContentGenerator()
    new_content = gen.generate_refresh_update(audit.post.content, audit.suggested_updates)
    
    if new_content:
        # Update the post content but keep it unpublished until review? 
        # Or probably just save it to a "draft_update" field. 
        # For simplicity, we overwrite and mark as drafted metadata on the audit object or creating a new revision.
        # Let's simple: Update the main content but set a flag in title [REFRESHED DRAFT]
        
        # Actually better: Update the content and set last_refreshed_at = now
        audit.post.content = new_content
        audit.post.last_refreshed_at = timezone.now()
        audit.post.freshness_score = 100
        audit.post.save()
        
        audit.status = 'applied'
        audit.save()
        return f"Refreshed content for {audit.post.topic}"

@shared_task
def analyze_failure_log(log_id):
    """
    Agent 7: Failure Analyst - Analysis Phase
    """
    from .models import FailureLog, AIConfig
    from .ai.generator import ContentGenerator
    import json
    
    try:
        flog = FailureLog.objects.get(id=log_id)
        flog.status = 'analyzing'
        flog.save()
        
        config = AIConfig.objects.filter(is_active=True).first()
        if not config: return "No AI Config"
        
        gen = ContentGenerator()
        analysis_json = gen.analyze_failure(flog.logs_dump, flog.description)
        
        if analysis_json:
            flog.analysis_report = json.loads(analysis_json)
            flog.status = 'analyzed'
            flog.save()
            return f"Analyzed Failure: {flog.title}"
        return "Analysis Failed"
    except Exception as e:
        return str(e)

@shared_task
def generate_failure_post(log_id):
    """
    Agent 7: Failure Analyst - Storytelling Phase
    """
    from .models import FailureLog, BlogPost, AIConfig
    from .ai.generator import ContentGenerator
    
    try:
        flog = FailureLog.objects.get(id=log_id)
        config = AIConfig.objects.filter(is_active=True).first()
        if not config: return "No AI Config"
        
        gen = ContentGenerator()
        story = gen.write_failure_story(flog)
        
        if story:
            flog.story_draft = story
            flog.status = 'drafted'
            flog.save()
            
            # Create Blog Post Draft
            BlogPost.objects.create(
                topic=f"Failure Story: {flog.title}",
                content=story,
                is_published=False
            )
            return f"Story generated for {flog.title}"
        return "Story Generation Failed"
    except Exception as e:
        return str(e)

@shared_task
def scan_strategic_niches():
    """
    Agent 8: Strategic Niche Explorer - Discovery Phase
    Monitors Reddit, SO, GitHub for opportunities.
    """
    from .models import NicheOpportunity, AIConfig
    from .ai.generator import ContentGenerator
    import json
    import random
    
    # Simulation: We would scrape here. For now, using simulated discovered topics.
    # In production, use your Reddit/GitHub scrapers.
    simulated_topics = [
        "How to secure Ubuntu 24.04 for ISP logging compliance",
        "Django 5.0 async views performance benchmarks",
        "Troubleshooting Cisco SD-WAN vEdge certificate expiry",
        "Best practices for local LLM on RTX 4060 laptop",
        "Automating MikroTik backups with Python and Nornir"
    ]
    
    config = AIConfig.objects.filter(is_active=True).first()
    if not config: return "No AI Config"
    
    gen = ContentGenerator()
    results = []
    
    for topic in simulated_topics:
        # Deduplicate
        if NicheOpportunity.objects.filter(topic=topic).exists():
            continue
            
        # Analyze
        data = gen.analyze_niche_potential(topic, context_data="Simulated scrape context...")
        
        if data:
            try:
                # data is already a dict from _generate
                opp = NicheOpportunity.objects.create(
                    topic=topic,
                    tier=data.get('tier', 'tier3'),
                    search_volume=data.get('search_volume_estimate', 0),
                    keyword_difficulty=data.get('keyword_difficulty', 50),
                    growth_rate=data.get('growth_rate_estimate', 0),
                    analysis_data=data,
                    content_angle=data.get('recommended_angle', ''),
                    status='analyzed'
                )
                results.append(opp.topic)
            except Exception as e:
                print(f"Task Error for {topic}: {e}")
                continue
                
    return f"Discovered & Analyzed {len(results)} Niches."
