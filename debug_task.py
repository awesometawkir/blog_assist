import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'TrendSurfer.settings')
django.setup()

from core.tasks import scan_problems

def debug_scan():
    print("Running scan_problems()...")
    try:
        result = scan_problems()
        print(f"Result: {result}")
    except Exception as e:
        print(f"Task Failed: {e}")

if __name__ == "__main__":
    debug_scan()
