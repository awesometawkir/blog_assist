import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'TrendSurfer.settings')
django.setup()

from core.tasks import scan_bd_market

def run_scan():
    print("Running BD Market Scan...")
    result = scan_bd_market()
    print(result)

if __name__ == "__main__":
    run_scan()
