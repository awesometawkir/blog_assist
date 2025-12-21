from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard, name='dashboard'),
    path('settings/', views.dashboard, name='settings'), # Reusing dashboard for settings as it contains the forms
    path('config/add/', views.add_ai_config, name='add_ai_config'),
    path('config/delete/<int:config_id>/', views.delete_ai_config, name='delete_ai_config'),
    path('source/add/', views.add_source, name='add_source'),
    path('source/delete/<int:source_id>/', views.delete_source, name='delete_source'),
    path('trigger_scrape/', views.trigger_scrape, name='trigger_scrape'),
    path('generate/comparison/', views.generate_comparison, name='generate_comparison'),
    path('rescue/scan/', views.trigger_rescue_scan, name='trigger_rescue_scan'),
    path('rescue/generate/', views.generate_rescue_content, name='generate_rescue_content'),
    path('problems/trigger', views.trigger_problem_scan, name='trigger_problem_scan'),
    
    
    # Market Dominator
    path('bd/trigger', views.trigger_bd_scan, name='trigger_bd_scan'),
    path('bd/generate', views.generate_bd_content, name='generate_bd_content'),
    
    # Skyscraper
    path('skyscraper/add', views.add_skyscraper_target, name='add_skyscraper_target'),
    path('skyscraper/analyze', views.trigger_skyscraper_analysis, name='trigger_skyscraper_analysis'),
    path('generate-skyscraper/', views.generate_skyscraper, name='generate_skyscraper'),
    
    # Content Refresh Agent
    path('trigger-refresh-scan/', views.trigger_refresh_scan, name='trigger_refresh_scan'),
    path('approve-refresh-plan/', views.approve_refresh_plan, name='approve_refresh_plan'),
    
    # Failure Analyst Agent
    path('failure/add', views.add_failure_log, name='add_failure_log'),
    path('failure/analyze', views.trigger_failure_analysis, name='trigger_failure_analysis'),
    path('failure/generate', views.generate_failure_story, name='generate_failure_story'),
    
    # Agent 8: Niche Explorer
    path('niche/scan', views.trigger_niche_scan, name='trigger_niche_scan'),

    # AI Summary Regeneration
    path('trends/regenerate-summaries/', views.regenerate_summaries, name='regenerate_summaries'),

    # Draft Viewers
    path('failures/<int:failure_id>/view-draft/', views.view_failure_draft, name='view_failure_draft'),
    path('rescues/<int:rescue_id>/view-draft/', views.view_tutorial_draft, name='view_tutorial_draft'),
    
    # Async Scan Control
    path('scan/status/', views.check_scan_status, name='check_scan_status'),
    path('scan/stop/', views.stop_scan, name='stop_scan'),
]
