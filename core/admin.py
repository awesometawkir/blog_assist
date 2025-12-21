"""
TrendSurfer 2025/2026 - Django Admin Configuration
Comprehensive admin interface for all intelligent agents
"""

from django.contrib import admin
from django.utils.html import format_html
from .models import (
    AIConfig, BDTechOpportunity, BlogPost, ContentAudit,
    FailureLog, MonitoringSource, NicheOpportunity,
    SkyscraperTarget, TechnicalProblem, Trend, TutorialRescue
)


@admin.register(AIConfig)
class AIConfigAdmin(admin.ModelAdmin):
    list_display = ['model_name', 'is_active', 'created_at']
    list_filter = ['is_active', 'created_at']
    search_fields = ['model_name']
    readonly_fields = ['created_at']


@admin.register(MonitoringSource)
class MonitoringSourceAdmin(admin.ModelAdmin):
    list_display = ['name', 'source_type', 'url_or_handle']
    list_filter = ['source_type']
    search_fields = ['name', 'url_or_handle']
    ordering = ['source_type', 'name']


@admin.register(Trend)
class TrendAdmin(admin.ModelAdmin):
    list_display = ['title_short', 'source', 'relevance_score', 'status', 'is_suggested', 'detected_at']
    list_filter = ['status', 'is_suggested', 'detected_at']
    search_fields = ['title', 'summary', 'relevance_reason']
    readonly_fields = ['detected_at']
    ordering = ['-relevance_score', '-detected_at']

    def title_short(self, obj):
        return obj.title[:100] + '...' if len(obj.title) > 100 else obj.title
    title_short.short_description = 'Title'


@admin.register(BlogPost)
class BlogPostAdmin(admin.ModelAdmin):
    list_display = ['topic_short', 'trend', 'is_published', 'created_at']
    list_filter = ['is_published', 'created_at']
    search_fields = ['topic', 'content']
    readonly_fields = ['created_at']
    ordering = ['-created_at']

    def topic_short(self, obj):
        return obj.topic[:80] + '...' if len(obj.topic) > 80 else obj.topic
    topic_short.short_description = 'Topic'


@admin.register(TutorialRescue)
class TutorialRescueAdmin(admin.ModelAdmin):
    list_display = ['original_title_short', 'opportunity_score', 'status', 'detected_at']
    list_filter = ['status', 'detected_at']
    search_fields = ['original_title', 'original_url', 'author']
    readonly_fields = ['detected_at']
    ordering = ['-opportunity_score', '-detected_at']

    def original_title_short(self, obj):
        return obj.original_title[:80] + '...' if len(obj.original_title) > 80 else obj.original_title
    original_title_short.short_description = 'Original Title'


@admin.register(TechnicalProblem)
class TechnicalProblemAdmin(admin.ModelAdmin):
    list_display = ['title_short', 'source', 'relevance_score', 'status', 'created_at']
    list_filter = ['status', 'source', 'priority', 'created_at']
    search_fields = ['title', 'description', 'url']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-relevance_score', '-created_at']

    def title_short(self, obj):
        return obj.title[:80] + '...' if len(obj.title) > 80 else obj.title
    title_short.short_description = 'Problem Title'


@admin.register(BDTechOpportunity)
class BDTechOpportunityAdmin(admin.ModelAdmin):
    list_display = ['keyword_short', 'search_volume', 'competition_score', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['keyword']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-search_volume', '-created_at']

    def keyword_short(self, obj):
        return obj.keyword[:60] + '...' if len(obj.keyword) > 60 else obj.keyword
    keyword_short.short_description = 'Keyword'


@admin.register(SkyscraperTarget)
class SkyscraperTargetAdmin(admin.ModelAdmin):
    list_display = ['keyword_short', 'opportunity_score', 'search_volume', 'status', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['keyword', 'competitor_url']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-opportunity_score', '-created_at']

    def keyword_short(self, obj):
        return obj.keyword[:80] + '...' if len(obj.keyword) > 80 else obj.keyword
    keyword_short.short_description = 'Target Keyword'


@admin.register(ContentAudit)
class ContentAuditAdmin(admin.ModelAdmin):
    list_display = ['post', 'status', 'audit_date']
    list_filter = ['status', 'audit_date']
    search_fields = ['post__topic', 'suggested_updates']
    readonly_fields = ['audit_date']
    ordering = ['-audit_date']


@admin.register(FailureLog)
class FailureLogAdmin(admin.ModelAdmin):
    list_display = ['title_short', 'status', 'created_at', 'view_draft']
    list_filter = ['status', 'created_at']
    search_fields = ['title', 'description', 'logs_dump']
    readonly_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']

    def title_short(self, obj):
        return obj.title[:80] + '...' if len(obj.title) > 80 else obj.title
    title_short.short_description = 'Title'

    def view_draft(self, obj):
        if obj.story_draft:
            return format_html(
                '<a href="/failures/{}/view-draft/" class="button" target="_blank">View Draft</a>',
                obj.id
            )
        return '-'
    view_draft.short_description = 'Draft'


@admin.register(NicheOpportunity)
class NicheOpportunityAdmin(admin.ModelAdmin):
    list_display = ['topic_short', 'tier', 'search_volume', 'status', 'created_at']
    list_filter = ['status', 'tier', 'created_at']
    search_fields = ['topic']
    readonly_fields = ['created_at']
    ordering = ['-search_volume', '-created_at']

    def topic_short(self, obj):
        return obj.topic[:80] + '...' if len(obj.topic) > 80 else obj.topic
    topic_short.short_description = 'Topic'


# Customize admin site header and title
admin.site.site_header = "TrendSurfer AI 2025 - Admin Dashboard"
admin.site.site_title = "TrendSurfer Admin"
admin.site.index_title = "Autonomous Content Intelligence System"
