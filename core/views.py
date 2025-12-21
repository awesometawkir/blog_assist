from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.views.decorators.http import require_POST
from django.http import JsonResponse
from django.db import models
import requests
import logging
from .models import AIConfig, MonitoringSource, Trend, TutorialRescue, TechnicalProblem, BDTechOpportunity, SkyscraperTarget, ContentAudit
from .forms import AIConfigForm, MonitoringSourceForm

logger = logging.getLogger(__name__)

def check_scan_status(request):
    from core.scan_manager import ScanManager
    scan_id = request.GET.get('scan_id')
    if not scan_id:
        return JsonResponse({'status': 'error', 'message': 'No scan_id provided'}, status=400)
    
    manager = ScanManager()
    status_data = manager.get_status(scan_id)
    
    if status_data:
        return JsonResponse(status_data)
    return JsonResponse({'status': 'error', 'message': 'Scan not found'}, status=404)

@require_POST
def stop_scan(request):
    from core.scan_manager import ScanManager
    scan_id = request.POST.get('scan_id')
    if not scan_id:
         return JsonResponse({'status': 'error', 'message': 'No scan_id provided'}, status=400)
         
    manager = ScanManager()
    if manager.stop_scan(scan_id):
        return JsonResponse({'status': 'success', 'message': 'Stop signal sent.'})
    return JsonResponse({'status': 'error', 'message': 'Scan not found or already stopped'}, status=404)

def dashboard(request):
    from .models import AIConfig, MonitoringSource, Trend, TutorialRescue, ContentAudit, FailureLog, NicheOpportunity, BlogPost
    from django.db.models import Count, Avg, Sum

    ai_configs = AIConfig.objects.all()
    sources = MonitoringSource.objects.all()
    trends = Trend.objects.all().order_by('-detected_at')[:50]
    rescues = TutorialRescue.objects.all().order_by('-detected_at', '-opportunity_score')
    problems = TechnicalProblem.objects.filter(status__in=['new', 'researching']).order_by('-created_at', '-priority')

    # Market Dominator
    bd_opps = BDTechOpportunity.objects.filter(status__in=['new', 'drafted']).order_by('-created_at', '-search_volume')[:20]

    # Skyscraper
    skyscraper_targets = SkyscraperTarget.objects.all().order_by('-created_at')

    # Content Refresh
    pending_audits = ContentAudit.objects.filter(status='pending').order_by('-audit_date')

    # Failure Analyst
    failure_logs = FailureLog.objects.all().order_by('-created_at')

    # Niche Explorer
    niche_opps = NicheOpportunity.objects.all().order_by('-created_at', 'tier')

    # Statistics
    stats = {
        'total_trends': Trend.objects.count(),
        'high_value_trends': Trend.objects.filter(relevance_score__gte=7).count(),
        'total_rescues': TutorialRescue.objects.count(),
        'total_problems': TechnicalProblem.objects.count(),
        'high_priority_problems': TechnicalProblem.objects.filter(priority='high').count(),
        'bd_opportunities': BDTechOpportunity.objects.count(),
        'total_niches': NicheOpportunity.objects.count(),
        'tier1_niches': NicheOpportunity.objects.filter(tier='tier1').count(),
        'tier2_niches': NicheOpportunity.objects.filter(tier='tier2').count(),
        'tier3_niches': NicheOpportunity.objects.filter(tier='tier3').count(),
        'total_blog_posts': BlogPost.objects.count(),
        'published_posts': BlogPost.objects.filter(is_published=True).count(),
        'avg_relevance': Trend.objects.aggregate(Avg('relevance_score'))['relevance_score__avg'] or 0,
        'total_search_volume': BDTechOpportunity.objects.aggregate(Sum('search_volume'))['search_volume__sum'] or 0,
        'controversies': Trend.objects.filter(is_controversy=True).count(),
        'stale_content': BlogPost.objects.filter(freshness_score__lt=70).count(),
    }

    return render(request, 'core/dashboard.html', {
        'ai_configs': ai_configs,
        'sources': sources,
        'trends': trends,
        'rescues': rescues,
        'problems': problems,
        'bd_opps': bd_opps,
        'skyscraper_targets': skyscraper_targets,
        'pending_audits': pending_audits,
        'failure_logs': failure_logs,
        'niche_opps': niche_opps,
        'stats': stats,
    })

@require_POST
def trigger_rescue_scan(request):
    """Triggers the tutorial scanner task."""
    from .tasks import scan_for_tutorials
    from django.http import JsonResponse
    try:
        # For demo, run synchronously to show results immediately
        scan_for_tutorials()
        return JsonResponse({'status': 'success', 'message': 'Scan complete! Found candidates.'})
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

@require_POST
def trigger_problem_scan(request):
    from django.http import JsonResponse
    from core.scan_manager import ScanManager
    from core.tasks import scan_problems

    try:
        manager = ScanManager()
        scan_id = manager.start_scan(scan_problems)
        
        return JsonResponse({
            'status': 'started',
            'scan_id': scan_id,
            'message': 'Solution Hunter scan started in background...'
        })
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Problem scan start error: {e}")
        return JsonResponse({
            'status': 'error',
            'message': f'Scan failed to start: {str(e)}'
        }, status=500)

@require_POST
def generate_rescue_content(request):
    """Generates the continuation for a specific rescue candidate."""
    from .models import TutorialRescue, AIConfig, BlogPost
    from .ai.generator import ContentGenerator
    from django.http import JsonResponse
    
    rescue_id = request.POST.get('rescue_id')
    try:
        rescue = TutorialRescue.objects.get(id=rescue_id)
        
        # Check AI Config
        if not AIConfig.objects.filter(is_active=True).exists():
            return JsonResponse({'status': 'error', 'message': 'No active AI Config'}, status=400)
            
        gen = ContentGenerator()
        content = gen.generate_continuation(rescue)
        
        if content:
            rescue.draft_content = content
            rescue.status = 'drafted'
            rescue.save()
            
            # Create Blog Post draft
            BlogPost.objects.create(
                topic=f"Continuation: {rescue.original_title} (Part 2)",
                content=content,
                is_published=False
            )
            
            return JsonResponse({'status': 'success', 'message': 'Draft generated successfully!'})
        else:
            return JsonResponse({'status': 'error', 'message': 'AI Generation Failed'}, status=500)
            
    except TutorialRescue.DoesNotExist:
        return JsonResponse({'status': 'error', 'message': 'Rescue candidate not found'}, status=404)
    except Exception as e:
        return JsonResponse({'status': 'error', 'message': str(e)}, status=500)

def validate_openrouter(api_key, model_name):
    try:
        response = requests.post(
            url="https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": model_name,
                "messages": [{"role": "user", "content": "test"}]
            },
            timeout=10
        )
        if response.status_code == 200:
            return True, "Success"
        else:
            try:
                error_msg = response.json().get('error', {}).get('message', 'Unknown Error')
            except:
                error_msg = f"Error {response.status_code}"
            return False, error_msg
    except Exception as e:
        return False, str(e)

@require_POST
def add_ai_config(request):
    model_name = request.POST.get('model_name')
    api_key = request.POST.get('api_key')
    
    # Simple validation because we are using manual fields in dashboard for better UX
    if not model_name or not api_key:
        messages.error(request, "Model Name and API Key are required.")
        return redirect('dashboard')

    # Validate Key
    is_valid, msg = validate_openrouter(api_key, model_name)
    if not is_valid:
        messages.error(request, f"Validation Failed: {msg}")
        return redirect('dashboard')

    # Save
    AIConfig.objects.create(model_name=model_name, api_key=api_key)
    messages.success(request, f"Successfully validated and saved config for {model_name}")
    return redirect('dashboard')

@require_POST
def delete_ai_config(request, config_id):
    config = get_object_or_404(AIConfig, id=config_id)
    config.delete()
    messages.success(request, "AI Configuration deleted.")
    return redirect('dashboard')

@require_POST
def add_source(request):
    form = MonitoringSourceForm(request.POST)
    if form.is_valid():
        form.save()
        messages.success(request, "Monitoring source added successfully.")
    else:
        messages.error(request, "Error adding source. Please check inputs.")
    return redirect('dashboard')

@require_POST
def delete_source(request, source_id):
    source = get_object_or_404(MonitoringSource, id=source_id)
    source.delete()
    messages.success(request, "Source deleted.")
    return redirect('dashboard')

@require_POST
def trigger_scrape(request):
    from .tasks import monitor_sources
    from django.http import JsonResponse
    import logging

    try:
        monitor_sources() # Run synchronously
        
        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.META.get('HTTP_ACCEPT', ''):
            return JsonResponse({'status': 'success', 'message': 'Scraping completed. Trends updated.'})
            
        messages.success(request, "Scraping completed. Trends updated.")
    
    except Exception as e:
        logger = logging.getLogger(__name__)
        logger.error(f"Scraping Error: {e}")
        error_message = str(e)
        if "database is locked" in error_message:
            error_message = "Database is busy. Please try again in a few seconds."

        if request.headers.get('x-requested-with') == 'XMLHttpRequest' or 'application/json' in request.META.get('HTTP_ACCEPT', ''):
            return JsonResponse({'status': 'error', 'message': error_message}, status=500)
        
        messages.error(request, f"Error: {error_message}")

    return redirect('dashboard')

@require_POST
def generate_comparison(request):
    try:
        from .models import BlogPost
        from .ai.generator import ContentGenerator
        
        trend_id = request.POST.get('trend_id')
        user_benchmarks = request.POST.get('user_benchmarks', '')
        
        trend = get_object_or_404(Trend, id=trend_id)
        config = AIConfig.objects.filter(is_active=True).first()
        
        if not config:
            messages.error(request, "No active AI Configuration found.")
            return redirect('dashboard')

        generator = ContentGenerator()
        
        # Phase 3 Generation
        content = generator.generate_comparison(trend, trend.analysis_data, user_benchmarks)
        
        if content:
            # Save User Benchmarks
            trend.user_benchmarks = user_benchmarks
            trend.status = 'drafted'
            trend.save()
            
            # Create Blog Post Draft
            BlogPost.objects.create(
                trend=trend,
                topic=f"Comparison: {trend.title}",
                content=content
            )
            messages.success(request, f"Comparison draft generated for {trend.title}")
        else:
            messages.error(request, "Failed to generate content. Check logs.")
            
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"Generate Comparison Error: {e}")
        messages.error(request, f"Error: {str(e)}")
        
    return redirect('dashboard')

@require_POST
def trigger_bd_scan(request):
    from django.http import JsonResponse
    from core.scan_manager import ScanManager
    from core.tasks import scan_bd_market

    try:
        manager = ScanManager()
        scan_id = manager.start_scan(scan_bd_market)

        return JsonResponse({
            'status': 'started',
            'scan_id': scan_id,
            'message': 'Market Dominator scan started in background...'
        })
    except Exception as e:
        import logging
        logger = logging.getLogger(__name__)
        logger.error(f"BD market scan error: {e}")
        return JsonResponse({
            'status': 'error',
            'message': f'Scan failed: {str(e)}'
        }, status=500)

@require_POST
def generate_bd_content(request):
    opp_id = request.POST.get('opp_id')
    try:
        from core.tasks import generate_dominance_post
        from django.http import JsonResponse
        result = generate_dominance_post(opp_id)
        return JsonResponse({'status': 'success', 'message': result})
    except Exception as e:
        from django.http import JsonResponse
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
def add_skyscraper_target(request):
    from .models import SkyscraperTarget
    keyword = request.POST.get('keyword')
    url = request.POST.get('url')
    
    if keyword and url:
        SkyscraperTarget.objects.create(keyword=keyword, competitor_url=url)
        messages.success(request, f"Added Skyscraper Target: {keyword}")
    else:
        messages.error(request, "Keyword and URL required")
    return redirect('dashboard')

@require_POST
def trigger_skyscraper_analysis(request):
    target_id = request.POST.get('target_id')
    try:
        from core.tasks import analyze_skyscraper_target
        from django.http import JsonResponse
        # Sync for demo
        analyze_skyscraper_target(target_id)
        return JsonResponse({'status': 'success', 'message': 'Analysis Complete'})
    except Exception as e:
        from django.http import JsonResponse
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
def generate_skyscraper(request):
    target_id = request.POST.get('target_id')
    try:
        from core.tasks import generate_skyscraper_content
        from django.http import JsonResponse
        # Sync for demo
        generate_skyscraper_content(target_id)
        return JsonResponse({'status': 'success', 'message': 'Draft Generated'})
    except Exception as e:
        from django.http import JsonResponse
        return JsonResponse({'status': 'error', 'message': str(e)})
@require_POST
def add_failure_log(request):
    from .models import FailureLog
    title = request.POST.get('title')
    description = request.POST.get('description')
    logs = request.POST.get('logs')
    
    if title and logs:
        FailureLog.objects.create(title=title, description=description, logs_dump=logs)
        messages.success(request, f"Logged Failure: {title}")
    else:
        messages.error(request, "Title and Logs required")
    return redirect('dashboard')

@require_POST
def trigger_failure_analysis(request):
    log_id = request.POST.get('log_id')
    try:
        from core.tasks import analyze_failure_log
        from django.http import JsonResponse
        analyze_failure_log(log_id) # Sync for demo
        return JsonResponse({'status': 'success', 'message': 'Analysis Complete'})
    except Exception as e:
        from django.http import JsonResponse
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
def generate_failure_story(request):
    log_id = request.POST.get('log_id')
    try:
        from core.tasks import generate_failure_post
        from django.http import JsonResponse
        generate_failure_post(log_id) # Sync for demo
        return JsonResponse({'status': 'success', 'message': 'Story Drafted'})
    except Exception as e:
        from django.http import JsonResponse
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
def trigger_refresh_scan(request):
    """Triggers the content refresh scan task."""
    try:
        from core.tasks import scan_for_stale_content
        from core.scan_manager import ScanManager
        from django.http import JsonResponse
        
        manager = ScanManager()
        scan_id = manager.start_scan(scan_for_stale_content)
        
        return JsonResponse({
            'status': 'started', 
            'scan_id': scan_id,
            'message': 'Audit scan started...'
        })
    except Exception as e:
        from django.http import JsonResponse
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
def approve_refresh_plan(request):
    """Approves and applies a refresh plan."""
    audit_id = request.POST.get('audit_id')
    try:
        from core.tasks import generate_refresh_draft
        from django.http import JsonResponse
        result = generate_refresh_draft(audit_id) # Sync for demo
        return JsonResponse({'status': 'success', 'message': result})
    except Exception as e:
        from django.http import JsonResponse
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
def trigger_niche_scan(request):
    """Triggers the strategic niche exploration scan."""
    try:
        from core.tasks import scan_strategic_niches
        from core.scan_manager import ScanManager
        from django.http import JsonResponse
        
        manager = ScanManager()
        scan_id = manager.start_scan(scan_strategic_niches)
        
        return JsonResponse({
            'status': 'started',
            'scan_id': scan_id,
            'message': 'Strategy scan started...'
        })
    except Exception as e:
        from django.http import JsonResponse
        return JsonResponse({'status': 'error', 'message': str(e)})

@require_POST
def regenerate_summaries(request):
    """Regenerate AI summaries for all trends without summaries"""
    try:
        from .models import Trend, AIConfig
        from .ai.generator import ContentGenerator

        config = AIConfig.objects.filter(is_active=True).first()
        if not config:
            return JsonResponse({
                'status': 'error',
                'message': 'No active AI configuration. Please add your OpenRouter API key first.'
            }, status=400)

        # Find trends without summaries or with short summaries
        trends_to_update = Trend.objects.filter(
            models.Q(summary__isnull=True) |
            models.Q(summary='') |
            models.Q(summary__startswith='Trending topic:') |
            models.Q(summary__startswith='Community discussion')
        )[:20]  # Limit to 20 at a time

        if not trends_to_update.exists():
            return JsonResponse({
                'status': 'success',
                'message': 'All trends already have AI-generated summaries!'
            })

        # ContentGenerator() doesn't take parameters - it gets config from database itself
        generator = ContentGenerator()
        updated_count = 0

        for trend in trends_to_update:
            try:
                # Get source name
                source_name = trend.source.name if trend.source else 'Unknown'

                # Analyze trend
                analysis = generator.analyze_trend(trend.title, trend.title, source_name)

                if analysis and analysis.get('summary'):
                    trend.summary = analysis.get('summary', '')
                    trend.relevance_score = analysis.get('relevance_score', 0)
                    trend.is_suggested = analysis.get('is_suggested', False)
                    trend.save()
                    updated_count += 1
                    logger.info(f"Updated summary for: {trend.title}")
            except Exception as e:
                logger.error(f"Failed to update trend {trend.id}: {e}")
                continue

        return JsonResponse({
            'status': 'success',
            'message': f'Successfully generated summaries for {updated_count} trends!'
        })

    except Exception as e:
        logger.error(f"Error in regenerate_summaries: {e}")
        return JsonResponse({
            'status': 'error',
            'message': f'Error: {str(e)}'
        }, status=500)


def view_failure_draft(request, failure_id):
    """Display the AI-generated story draft for a failure log"""
    from .models import FailureLog
    from django.http import HttpResponse

    failure = get_object_or_404(FailureLog, id=failure_id)

    if not failure.story_draft:
        return HttpResponse(
            '<html><body style="font-family: sans-serif; padding: 40px; background: #1e293b; color: #cbd5e1;">'
            '<h1>No Draft Available</h1>'
            '<p>This failure has not been analyzed yet. The story draft will be generated automatically.</p>'
            '<p><a href="/" style="color: #60a5fa;">← Back to Dashboard</a></p>'
            '</body></html>'
        )

    html = f'''
    <html>
    <head>
        <title>Failure Story: {failure.title}</title>
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
                color: #cbd5e1;
                padding: 40px;
                max-width: 900px;
                margin: 0 auto;
                line-height: 1.8;
            }}
            h1 {{
                color: #f87171;
                border-bottom: 2px solid #dc2626;
                padding-bottom: 10px;
                margin-bottom: 30px;
            }}
            .meta {{
                background: #334155;
                padding: 20px;
                border-radius: 8px;
                margin-bottom: 30px;
                border-left: 4px solid #dc2626;
            }}
            .content {{
                background: #1e293b;
                padding: 30px;
                border-radius: 8px;
                border: 1px solid #475569;
                white-space: pre-wrap;
                font-size: 16px;
            }}
            a {{
                color: #60a5fa;
                text-decoration: none;
            }}
            a:hover {{
                text-decoration: underline;
            }}
        </style>
    </head>
    <body>
        <h1>💥 Failure Story Draft</h1>
        <div class="meta">
            <strong>Title:</strong> {failure.title}<br>
            <strong>Status:</strong> {failure.get_status_display()}<br>
            <strong>Created:</strong> {failure.created_at.strftime("%Y-%m-%d %H:%M")}
        </div>
        <div class="content">{failure.story_draft}</div>
        <p style="margin-top: 30px;">
            <a href="/">← Back to Dashboard</a> |
            <a href="/admin/core/failurelog/{failure.id}/change/">Edit in Admin</a>
        </p>
    </body>
    </html>
    '''

    return HttpResponse(html)


def view_tutorial_draft(request, rescue_id):
    """Display the AI-generated continuation draft for a tutorial rescue"""
    from .models import TutorialRescue
    from django.http import HttpResponse

    rescue = get_object_or_404(TutorialRescue, id=rescue_id)

    if not rescue.draft_content:
        return HttpResponse(
            '<html><body style="font-family: sans-serif; padding: 40px; background: #1e293b; color: #cbd5e1;">'
            '<h1>No Draft Available</h1>'
            '<p>This tutorial has not been rescued yet. Click "Rescue Series" to generate the continuation.</p>'
            '<p><a href="/" style="color: #60a5fa;">← Back to Dashboard</a></p>'
            '</body></html>'
        )

    html = f'''
    <html>
    <head>
        <title>Tutorial Rescue: {rescue.original_title}</title>
        <style>
            body {{
                font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
                background: linear-gradient(135deg, #1e293b 0%, #0f172a 100%);
                color: #cbd5e1;
                padding: 40px;
                max-width: 900px;
                margin: 0 auto;
                line-height: 1.8;
            }}
            h1 {{
                color: #34d399;
                border-bottom: 2px solid #10b981;
                padding-bottom: 10px;
                margin-bottom: 30px;
            }}
            .meta {{
                background: #334155;
                padding: 20px;
                border-radius: 8px;
                margin-bottom: 30px;
                border-left: 4px solid #10b981;
            }}
            .content {{
                background: #1e293b;
                padding: 30px;
                border-radius: 8px;
                border: 1px solid #475569;
                white-space: pre-wrap;
                font-size: 16px;
            }}
            a {{
                color: #60a5fa;
                text-decoration: none;
            }}
            a:hover {{
                text-decoration: underline;
            }}
        </style>
    </head>
    <body>
        <h1>🚑 Tutorial Rescue Draft</h1>
        <div class="meta">
            <strong>Original Title:</strong> {rescue.original_title}<br>
            <strong>Original URL:</strong> <a href="{rescue.original_url}" target="_blank">{rescue.original_url}</a><br>
            <strong>Opportunity Score:</strong> {rescue.opportunity_score}/10<br>
            <strong>Status:</strong> {rescue.get_status_display()}<br>
            <strong>Detected:</strong> {rescue.detected_at.strftime("%Y-%m-%d %H:%M")}
        </div>
        <div class="content">{rescue.draft_content}</div>
        <p style="margin-top: 30px;">
            <a href="/">← Back to Dashboard</a> |
            <a href="/admin/core/tutorialrescue/{rescue.id}/change/">Edit in Admin</a>
        </p>
    </body>
    </html>
    '''

    return HttpResponse(html)
