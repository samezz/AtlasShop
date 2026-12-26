from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from accounts.models import SecurityEvent, SignInWindow


class Command(BaseCommand):
    help = 'Remove old security events and expired sign-in counters.'

    def add_arguments(self, parser):
        parser.add_argument('--days', type=int, default=30, help='Days of security events to retain.')

    def handle(self, *args, **options):
        days = options['days']
        if days < 1:
            raise CommandError('--days must be at least 1.')
        now = timezone.now()
        events, _ = SecurityEvent.objects.filter(created_at__lt=now - timedelta(days=days)).delete()
        windows, _ = SignInWindow.objects.filter(
            started_at__lt=int((now - timedelta(days=1)).timestamp())
        ).delete()
        self.stdout.write(f'Removed {events} old security events and {windows} expired sign-in counters.')
