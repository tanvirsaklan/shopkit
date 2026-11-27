from datetime import timedelta

from django.core.management.base import BaseCommand
from django.utils import timezone

from tracking.models import AnalyticsEvent


class Command(BaseCommand):
    help = "Delete analytics events older than N days (default 180). Run from cron."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=180)

    def handle(self, *a, **o):
        n, _ = AnalyticsEvent.objects.filter(created_at__lt=timezone.now() - timedelta(days=o["days"])).delete()
        self.stdout.write(f"Deleted {n} events")
