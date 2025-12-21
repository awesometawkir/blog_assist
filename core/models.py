from django.db import models

class AIConfig(models.Model):
    model_name = models.CharField(max_length=100, help_text="e.g. anthropic/claude-3-sonnet")
    api_key = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.model_name

class MonitoringSource(models.Model):
    SOURCE_TYPES = [('reddit', 'Reddit'), ('hn', 'HackerNews'), ('x', 'Twitter/X')]
    name = models.CharField(max_length=100)
    source_type = models.CharField(choices=SOURCE_TYPES, max_length=20)
    url_or_handle = models.CharField(max_length=200, help_text="Subreddit name, HN url (usually implicit), or X handle")

    def __str__(self):
        return f"{self.source_type}: {self.name}"

class Trend(models.Model):
    STATUS_CHOICES = [
        ('new', 'New'),
        ('drafted', 'Drafted'),
        ('posted', 'Posted'),
        ('ignored', 'Ignored'),
    ]
    
    title = models.CharField(max_length=500)
    url = models.URLField(max_length=500, unique=True)
    source = models.ForeignKey(MonitoringSource, on_delete=models.CASCADE, null=True, blank=True)
    score = models.IntegerField(default=0)
    velocity = models.FloatField(default=0.0, help_text="Upvotes per minute")
    detected_at = models.DateTimeField(auto_now_add=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')

    # AI Analysis Fields
    summary = models.TextField(blank=True, null=True, help_text="AI generated summary")
    relevance_score = models.IntegerField(default=0, help_text="1-10 score")
    relevance_reason = models.TextField(blank=True, null=True)
    is_suggested = models.BooleanField(default=False)
    
    # Controversy Mining Fields
    is_controversy = models.BooleanField(default=False, help_text="Is this a 'vs' debate?")
    user_benchmarks = models.TextField(blank=True, null=True, help_text="User provided lab results")
    analysis_data = models.JSONField(blank=True, null=True, help_text="AI Analysis: Heat Score, Sides, etc.")

    def __str__(self):
        return f"{self.title} ({self.velocity:.2f} vel)"

class TutorialRescue(models.Model):
    STATUS_CHOICES = [
        ('discovered', 'Discovered'),
        ('analyzed', 'Analyzed'),
        ('drafted', 'Drafted'),
        ('published', 'Published'),
        ('discarded', 'Discarded'),
    ]

    original_title = models.CharField(max_length=500)
    original_url = models.URLField(unique=True)
    author = models.CharField(max_length=100, blank=True)
    source_platform = models.CharField(max_length=50, default='Google/Web')
    
    detected_at = models.DateTimeField(auto_now_add=True)
    last_activity_date = models.DateField(blank=True, null=True, help_text="Author's last activity")
    
    # Analysis
    opportunity_score = models.IntegerField(default=0, help_text="1-10 Score")
    gap_analysis = models.JSONField(blank=True, null=True, help_text="Missing parts, lab requirements")
    
    # Workflow
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='discovered')
    draft_content = models.TextField(blank=True, null=True)

    def __str__(self):
        return f"Rescue: {self.original_title}"

class BlogPost(models.Model):
    trend = models.OneToOneField(Trend, on_delete=models.SET_NULL, null=True, blank=True)
    topic = models.CharField(max_length=255)
    content = models.TextField(help_text="Generated draft content")
    created_at = models.DateTimeField(auto_now_add=True)
    is_published = models.BooleanField(default=False)
    
    # Refresh/Maintenance Fields
    last_refreshed_at = models.DateTimeField(null=True, blank=True)
    freshness_score = models.IntegerField(default=100, help_text="Decays over time")

    def __str__(self):
        return self.topic

class ContentAudit(models.Model):
    post = models.ForeignKey(BlogPost, on_delete=models.CASCADE)
    audit_date = models.DateTimeField(auto_now_add=True)
    issues_found = models.JSONField(default=list, help_text="List of obsolete items")
    suggested_updates = models.TextField(help_text="AI suggestions")
    status = models.CharField(max_length=20, default='pending', choices=[('pending', 'Pending'), ('applied', 'Applied')])

    def __str__(self):
        return f"Audit for {self.post.topic}"

class TechnicalProblem(models.Model):
    SOURCE_CHOICES = [
        ('stackoverflow', 'Stack Overflow'),
        ('github', 'GitHub'),
        ('reddit', 'Reddit'),
    ]

    STATUS_CHOICES = [
        ('new', 'New'),
        ('researching', 'Researching'),
        ('solved', 'Solved'),
        ('published', 'Published'),
        ('skipped', 'Skipped'),
    ]

    source = models.CharField(max_length=50, choices=SOURCE_CHOICES)
    title = models.CharField(max_length=500)
    url = models.URLField(unique=True)
    description = models.TextField(blank=True)
    
    # Metrics
    views = models.IntegerField(default=0)
    score = models.IntegerField(default=0)
    answer_count = models.IntegerField(default=0)
    age_days = models.IntegerField(default=0)
    
    # Classification
    tags = models.JSONField(default=list)
    priority = models.CharField(max_length=20, default='medium') # high, medium, low
    relevance_score = models.FloatField(default=0.0) # AI calculated relevance
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"[{self.priority.upper()}] {self.title}"

class BDTechOpportunity(models.Model):
    STATUS_CHOICES = [
        ('new', 'New'),
        ('analyzed', 'Analyzed'),
        ('drafted', 'Drafted'),
        ('published', 'Published'),
    ]

    keyword = models.CharField(max_length=255, unique=True, help_text="e.g. 'cisco switch price bangladesh'")
    search_volume = models.IntegerField(default=0, help_text="Estimated monthly searches")
    competition_score = models.IntegerField(default=0, help_text="1 (Low) to 10 (High)")
    
    # Analysis
    ai_analysis = models.JSONField(blank=True, null=True, help_text="Strategy, audience, angles")
    content_draft = models.TextField(blank=True, null=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"🇧🇩 {self.keyword} (Vol: {self.search_volume})"

class SkyscraperTarget(models.Model):
    STATUS_CHOICES = [
        ('new', 'New'),
        ('analyzing', 'Analyzing Gaps'),
        ('gap_identified', 'Gaps Found'),
        ('drafting', 'Drafting Content'),
        ('completed', 'Completed'),
    ]

    keyword = models.CharField(max_length=255, help_text="Target Keyword")
    competitor_url = models.URLField(help_text="URL of current #1 ranking article")
    search_volume = models.IntegerField(default=0, help_text="Monthly Search Volume")
    
    # Analysis Data
    gap_analysis = models.JSONField(blank=True, null=True, help_text="Identified content/technical gaps")
    opportunity_score = models.IntegerField(default=0, help_text="Calculated Opportunity Score")
    
    # Content
    skyscraper_outline = models.TextField(blank=True, null=True)
    draft_content = models.TextField(blank=True, null=True)
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"🏗️ {self.keyword}"

class FailureLog(models.Model):
    STATUS_CHOICES = [
        ('new', 'New'),
        ('analyzed', 'Analyzed'),
        ('drafted', 'Drafted'),
        ('published', 'Published'),
    ]

    title = models.CharField(max_length=500, help_text="Short description of the failure")
    description = models.TextField(help_text="Context: What were you trying to do?")
    logs_dump = models.TextField(help_text="Paste error logs, configs, traceback")
    
    # AI Analysis
    analysis_report = models.JSONField(blank=True, null=True, help_text="Root Cause Analysis")
    story_draft = models.TextField(blank=True, null=True, help_text="The Failure Porn Story")
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='new')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"💥 Failure: {self.title}"

class NicheOpportunity(models.Model):
    TIER_CHOICES = [
        ('tier1', 'Top Tier (High Vol)'),
        ('tier2', 'Golden Opp (High Demand/Low Supply)'),
        ('tier3', 'Emerging (Growth)'),
    ]
    STATUS_CHOICES = [
        ('discovered', 'Discovered'),
        ('analyzed', 'Analyzed'),
        ('planned', 'Content Planned'),
    ]

    topic = models.CharField(max_length=500, help_text="Search Query or Topic")
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='tier2')
    
    # Metrics
    search_volume = models.IntegerField(default=0, help_text="Monthly Search Volume")
    keyword_difficulty = models.IntegerField(default=0, help_text="1-100")
    growth_rate = models.IntegerField(default=0, help_text="Monthly Growth %")
    
    # AI Analysis
    analysis_data = models.JSONField(blank=True, null=True, help_text="SERP Analysis, Revenue Potential")
    content_angle = models.TextField(blank=True, null=True, help_text="Recommended 'How to' or 'Guide' format")
    
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='discovered')
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"[{self.tier}] {self.topic}"
