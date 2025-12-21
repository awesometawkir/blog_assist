from django.core.management.base import BaseCommand
from core.tasks import monitor_sources

class Command(BaseCommand):
    help = 'Runs the daily monitoring of all sources'

    def handle(self, *args, **options):
        self.stdout.write("Starting daily monitoring...")
        monitor_sources()
        self.stdout.write(self.style.SUCCESS("Successfully completed daily monitoring"))
