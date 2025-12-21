import os
import django
import sys

# Setup Django
sys.path.append(r'd:\project\blog agent')
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'TrendSurfer.settings')
django.setup()

try:
    from core import views
    print("Successfully imported core.views")
    if hasattr(views, 'trigger_rescue_scan'):
        print("trigger_rescue_scan found!")
    else:
        print("ERROR: trigger_rescue_scan NOT FOUND in views")
        print("Available attributes:", dir(views))
except Exception as e:
    print(f"Import Error: {e}")
