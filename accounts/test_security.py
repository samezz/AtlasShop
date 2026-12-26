from datetime import UTC, datetime, timedelta
from io import StringIO
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from .models import SecurityEvent, SignInWindow
from .security import SIGN_IN_LIMIT, SIGN_IN_WINDOW_SECONDS, STAFF_ACTIVITY_KEY


class AccountSecurityTests(TestCase):
    start = datetime(2026, 1, 1, tzinfo=UTC)
    password = 'Test-only sign-in example 53!'

    @classmethod
    def setUpTestData(cls):
        accounts = get_user_model().objects
        cls.staff = accounts.create(
            username='staff', email='staff@example.com', is_staff=True, is_superuser=True,
        )
        cls.staff.set_password(cls.password)
        cls.staff.save(update_fields=['password'])
        cls.customer = accounts.create(username='customer', email='customer@example.com')

    def test_staff_sign_in_and_rejected_credentials_are_audited(self):
        url = reverse('admin:login')
        rejected = self.client.post(url, {'username': self.staff.email, 'password': 'wrong-test-password'})
        self.assertEqual(rejected.status_code, 200)
        event = SecurityEvent.objects.get(kind=SecurityEvent.Kind.SIGN_IN_REJECTED)
        self.assertIsNone(event.account_id)
        self.assertEqual(event.surface, SecurityEvent.Surface.ADMIN)
        self.assertEqual(event.ip_address, '127.0.0.1')

        accepted = self.client.post(url, {
            'username': self.staff.email, 'password': self.password, 'next': reverse('admin:index'),
        })
        self.assertRedirects(accepted, reverse('admin:index'))
        self.assertIn(STAFF_ACTIVITY_KEY, self.client.session)
        self.assertEqual(SecurityEvent.objects.get(kind=SecurityEvent.Kind.STAFF_SIGN_IN).account_id, self.staff.pk)

    def test_sign_in_limit_is_shared_and_expires_without_extending_the_block(self):
        admin_login = reverse('admin:login')
        storefront_login = reverse('accounts:login')
        with patch('accounts.security.timezone.now', return_value=self.start):
            for attempt in range(SIGN_IN_LIMIT):
                url = storefront_login if attempt % 2 else admin_login
                self.assertEqual(self.client.post(url, {}).status_code, 200)
            for url in (admin_login, storefront_login):
                response = self.client.post(url, {}, HTTP_X_FORWARDED_FOR='192.0.2.9')
                self.assertEqual(response.status_code, 429)
                self.assertEqual(response['Retry-After'], str(SIGN_IN_WINDOW_SECONDS))
            self.assertEqual(self.client.post(admin_login, {}, REMOTE_ADDR='192.0.2.8').status_code, 200)
        self.assertEqual(SecurityEvent.objects.filter(kind=SecurityEvent.Kind.SIGN_IN_THROTTLED).count(), 1)

        next_window = self.start + timedelta(seconds=SIGN_IN_WINDOW_SECONDS)
        with patch('accounts.security.timezone.now', return_value=next_window):
            self.assertEqual(self.client.post(admin_login, {}).status_code, 200)

    @override_settings(TRUSTED_LOGIN_PROXY_IPS=['192.0.2.12'])
    def test_only_a_configured_proxy_can_supply_one_client_ip(self):
        url = reverse('admin:login')
        pairs = (
            ('192.0.2.10', '192.0.2.20', '192.0.2.10'),
            ('192.0.2.12', '192.0.2.21', '192.0.2.21'),
            ('192.0.2.12', '192.0.2.22, 192.0.2.23', '192.0.2.12'),
        )
        for peer, forwarded, recorded in pairs:
            response = self.client.post(url, {}, REMOTE_ADDR=peer, HTTP_X_FORWARDED_FOR=forwarded)
            self.assertEqual(response.status_code, 200)
            self.assertEqual(SecurityEvent.objects.first().ip_address, recorded)

    @override_settings(STAFF_IDLE_TIMEOUT_SECONDS=900)
    def test_staff_activity_renews_timeout_and_expired_session_cannot_submit(self):
        change_url = reverse('admin:accounts_account_change', args=[self.customer.pk])
        self.client.force_login(self.staff)
        with patch('accounts.security.timezone.now', return_value=self.start):
            self.assertEqual(self.client.get(change_url).status_code, 200)
        with patch('accounts.security.timezone.now', return_value=self.start + timedelta(minutes=14)):
            self.assertEqual(self.client.get(change_url).status_code, 200)
        with patch('accounts.security.timezone.now', return_value=self.start + timedelta(minutes=29)):
            # A POST after the exact idle deadline must not reach the protected form.
            response = self.client.post(change_url, {'first_name': 'Should not save'})

        self.assertRedirects(response, f'{reverse("admin:login")}?next={change_url}')
        self.assertNotIn('_auth_user_id', self.client.session)
        self.customer.refresh_from_db()
        self.assertNotEqual(self.customer.first_name, 'Should not save')
        self.assertEqual(SecurityEvent.objects.get(kind=SecurityEvent.Kind.STAFF_IDLE_TIMEOUT).account_id, self.staff.pk)

    def test_customer_sessions_do_not_expire_and_denied_admin_access_is_logged_once(self):
        self.client.force_login(self.customer)
        with patch('accounts.security.timezone.now', return_value=self.start):
            self.client.get(reverse('admin:index'))
        with patch('accounts.security.timezone.now', return_value=self.start + timedelta(hours=1)):
            self.client.get(reverse('admin:index'))
            self.assertEqual(self.client.get(reverse('accounts:dashboard')).status_code, 200)
        self.assertNotIn(STAFF_ACTIVITY_KEY, self.client.session)
        self.assertEqual(SecurityEvent.objects.count(), 1)
        self.assertEqual(SecurityEvent.objects.get().kind, SecurityEvent.Kind.ADMIN_ACCESS_DENIED)

    def test_audit_log_is_superuser_only_and_read_only(self):
        event = SecurityEvent.objects.create(
            kind=SecurityEvent.Kind.SIGN_IN_REJECTED, surface=SecurityEvent.Surface.ADMIN,
        )
        index = reverse('admin:accounts_securityevent_changelist')
        delete = reverse('admin:accounts_securityevent_delete', args=[event.pk])
        accounts = get_user_model().objects
        regular_staff = accounts.create(username='staff2', email='staff2@example.com', is_staff=True)
        self.client.force_login(regular_staff)
        self.assertEqual(self.client.get(index).status_code, 403)
        self.client.force_login(self.staff)
        self.assertContains(self.client.get(reverse('admin:index')), f'href="{index}"')
        self.assertContains(self.client.get(index), 'Sign-in rejected')
        self.assertEqual(self.client.post(delete, {'post': 'yes'}).status_code, 403)
        self.assertTrue(SecurityEvent.objects.filter(pk=event.pk).exists())

    def test_csrf_rejections_do_not_consume_sign_in_attempts(self):
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post(reverse('admin:login'), {}).status_code, 403)
        self.assertFalse(SignInWindow.objects.exists())

    def test_pruning_keeps_recent_events_and_active_counters(self):
        with patch('accounts.security.timezone.now', return_value=self.start):
            SecurityEvent.objects.create(kind=SecurityEvent.Kind.SIGN_IN_REJECTED, surface=SecurityEvent.Surface.ADMIN)
            SignInWindow.objects.create(source='192.0.2.1', started_at=int(self.start.timestamp()))
        later = self.start + timedelta(days=31)
        with patch('accounts.security.timezone.now', return_value=later):
            recent = SecurityEvent.objects.create(
                kind=SecurityEvent.Kind.SIGN_IN_REJECTED, surface=SecurityEvent.Surface.ADMIN,
            )
            window = SignInWindow.objects.create(source='192.0.2.1', started_at=int(later.timestamp()))
            call_command('prune_security_events', stdout=StringIO())
        self.assertEqual(list(SecurityEvent.objects.all()), [recent])
        self.assertEqual(list(SignInWindow.objects.all()), [window])
