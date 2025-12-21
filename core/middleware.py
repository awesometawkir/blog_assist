"""
TrendSurfer 2025/2026 - Automatic Failure Detection Middleware
Captures all exceptions and automatically creates failure logs for content generation
"""

import traceback
import sys
from django.utils.deprecation import MiddlewareMixin
from .models import FailureLog, AIConfig
import logging

logger = logging.getLogger(__name__)


class AutomaticFailureDetectionMiddleware(MiddlewareMixin):
    """
    Automatically captures and logs all server errors for the Failure Lab.
    Converts crashes into content opportunities!
    """

    def process_exception(self, request, exception):
        """Capture exceptions and auto-create failure logs"""

        # Skip certain exceptions we don't want to log
        skip_exceptions = (
            'DisallowedHost',
            'PermissionDenied',
            'SuspiciousOperation',
        )

        if any(skip in str(type(exception).__name__) for skip in skip_exceptions):
            return None

        try:
            # Get the full traceback
            exc_type, exc_value, exc_traceback = sys.exc_info()
            tb_lines = traceback.format_exception(exc_type, exc_value, exc_traceback)
            full_traceback = ''.join(tb_lines)

            # Extract context
            path = request.path
            method = request.method
            user = request.user if hasattr(request, 'user') else 'Anonymous'

            # Create failure title
            title = f"{exception.__class__.__name__} in {path}"

            # Create description
            description = f"""
**Request Details:**
- Path: {path}
- Method: {method}
- User: {user}
- Time: Auto-captured by Failure Lab

**What Happened:**
The system encountered an error while processing this request.
This failure has been automatically logged for analysis and content generation.
"""

            # Check if this exact error was already logged recently (avoid duplicates)
            from django.utils import timezone
            from datetime import timedelta

            recent_cutoff = timezone.now() - timedelta(hours=1)
            existing = FailureLog.objects.filter(
                title=title,
                created_at__gte=recent_cutoff
            ).first()

            if not existing:
                # Create failure log
                failure_log = FailureLog.objects.create(
                    title=title[:500],  # Truncate to field length
                    description=description,
                    logs_dump=full_traceback,
                    status='new'
                )

                logger.info(f"🚨 Auto-captured failure: {title} (ID: {failure_log.id})")

                # Auto-trigger analysis if AI is configured
                self.auto_analyze_failure(failure_log)

        except Exception as e:
            # Don't let failure logging break the app
            logger.error(f"Failed to auto-log failure: {e}")

        # Return None to let Django handle the exception normally
        return None

    def auto_analyze_failure(self, failure_log):
        """Automatically analyze and generate story for the failure"""
        from .tasks import analyze_failure_log, generate_failure_post

        try:
            # Check if AI is configured
            if AIConfig.objects.filter(is_active=True).exists():
                # Trigger async analysis
                analyze_failure_log.delay(failure_log.id)
                logger.info(f"📊 Auto-analysis queued for failure ID: {failure_log.id}")

                # Auto-generate story after 10 seconds (give analysis time)
                from django.utils import timezone
                import threading

                def delayed_story_generation():
                    import time
                    time.sleep(10)  # Wait for analysis to complete
                    try:
                        generate_failure_post.delay(failure_log.id)
                        logger.info(f"✍️ Auto-story generation queued for failure ID: {failure_log.id}")
                    except:
                        pass

                # Run in background thread
                thread = threading.Thread(target=delayed_story_generation)
                thread.daemon = True
                thread.start()

        except Exception as e:
            logger.error(f"Auto-analysis failed: {e}")


class AutoContentPipelineMiddleware(MiddlewareMixin):
    """
    2025/2026 Feature: Automatic Content Pipeline
    Monitors all agent discoveries and auto-generates content for high-value opportunities
    """

    def process_view(self, request, view_func, view_args, view_kwargs):
        """Monitor successful operations and auto-trigger content generation"""

        # This runs before the view
        return None

    def process_response(self, request, response):
        """Check if any high-value content was discovered and auto-generate"""

        # Only process successful requests
        if response.status_code == 200:
            try:
                # Auto-generate for high-value trends (in background)
                self.auto_generate_trend_content()

                # Auto-generate for rescue opportunities
                self.auto_generate_rescue_content()

            except Exception as e:
                logger.error(f"Auto-content pipeline error: {e}")

        return response

    def auto_generate_trend_content(self):
        """Auto-generate content for high-value trends"""
        from .models import Trend, BlogPost

        try:
            # Find high-value trends without content
            high_value_trends = Trend.objects.filter(
                relevance_score__gte=8,
                status='new',
                is_suggested=True
            ).exclude(
                id__in=BlogPost.objects.values_list('trend_id', flat=True)
            )[:3]  # Limit to top 3

            if high_value_trends.exists():
                from .tasks import draft_trend

                for trend in high_value_trends:
                    # Queue content generation
                    draft_trend.delay(trend.id)
                    logger.info(f"🤖 Auto-generating content for trend: {trend.title}")

        except Exception as e:
            logger.error(f"Auto-trend generation error: {e}")

    def auto_generate_rescue_content(self):
        """Auto-generate rescue content for high-opportunity tutorials"""
        from .models import TutorialRescue, BlogPost

        try:
            # Find high-opportunity rescues without drafts
            high_opps = TutorialRescue.objects.filter(
                opportunity_score__gte=8,
                status='analyzed'
            )[:2]  # Limit to top 2

            if high_opps.exists():
                from .ai.generator import ContentGenerator
                from .models import AIConfig

                config = AIConfig.objects.filter(is_active=True).first()
                if config:
                    gen = ContentGenerator()

                    for rescue in high_opps:
                        try:
                            content = gen.generate_continuation(rescue)
                            if content:
                                rescue.draft_content = content
                                rescue.status = 'drafted'
                                rescue.save()

                                # Create blog post
                                BlogPost.objects.create(
                                    topic=f"Continuation: {rescue.original_title}",
                                    content=content,
                                    is_published=False
                                )

                                logger.info(f"🚑 Auto-rescued tutorial: {rescue.original_title}")
                        except:
                            pass

        except Exception as e:
            logger.error(f"Auto-rescue generation error: {e}")
