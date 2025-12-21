import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'TrendSurfer.settings')
django.setup()

from core.models import TechnicalProblem

def check_db():
    count = TechnicalProblem.objects.count()
    print(f"Total TechnicalProblems in DB: {count}")
    # Print status distribution
    from django.db.models import Count
    print(TechnicalProblem.objects.values('status').annotate(total=Count('status')))
    
    # Check if they match the filter in views.py
    visible_count = TechnicalProblem.objects.filter(status__in=['new', 'researching']).count()
    print(f"Visible in Dashboard (new/researching): {visible_count}")

if __name__ == "__main__":
    check_db()
