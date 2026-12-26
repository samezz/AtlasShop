from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from PIL import Image


class AccountManagerTests(TestCase):
    def test_create_superuser_keeps_email_and_username_in_their_own_fields(self):
        account = get_user_model().objects.create_superuser(
            first_name='Admin', last_name='Example', email='admin@example.test',
            username='shop-admin', password='Test-only admin provisioning 43!',
        )
        account.refresh_from_db()

        self.assertEqual(account.email, 'admin@example.test')
        self.assertEqual(account.username, 'shop-admin')
        self.assertTrue(account.is_staff and account.is_superuser)


class AccountAdminTests(TestCase):
    def test_account_editor_shows_the_selected_customers_saved_profile(self):
        accounts = get_user_model().objects
        staff = accounts.create(
            username='admin', email='admin@example.com', is_staff=True, is_superuser=True,
        )
        address = {
            'address_line_1': '123 Main Street', 'address_line_2': 'Apt 5',
            'city': 'Stockholm', 'state': 'Stockholm County', 'country': 'Sweden',
        }
        customer = accounts.create(
            username='customer', email='customer@example.com',
            profile_picture='photos/profiles/customer.png', **address,
        )
        other_customer = accounts.create(username='other', email='other@example.com')
        self.client.force_login(staff)

        response = self.client.get(reverse('admin:accounts_account_change', args=[customer.pk]))

        self.assertContains(response, 'Profile')
        self.assertContains(response, 'Saved billing address')
        self.assertContains(response, f'src="{customer.profile_picture.url}"')
        fields = response.context['adminform'].form.fields
        self.assertNotIn('profile_picture', fields)
        for field, value in address.items():
            self.assertContains(response, f'field-{field}')
            self.assertContains(response, f'<div class="readonly">{value}</div>', html=True)
            self.assertNotIn(field, fields)
        self.assertIn('password', fields)
        self.assertIn('is_active', fields)

        response = self.client.get(reverse('admin:accounts_account_change', args=[other_customer.pk]))
        self.assertContains(response, 'No profile photo')
        self.assertNotContains(response, address['address_line_1'])
        self.assertNotContains(response, customer.profile_picture.url)


class AccountSettingsTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create(
            username='settings-user', email='settings@example.com', first_name='Demo', last_name='Customer',
        )
        self.client.force_login(self.user)
        self.url = reverse('accounts:settings')
        self.profile_data = {
            'form_type': 'profile', 'first_name': 'Demo', 'last_name': 'Customer', 'username': 'settings-user',
        }

    def test_settings_keeps_password_fields_without_autofocusing_them(self):
        response = self.client.get(self.url)

        self.assertContains(response, 'Account details')
        self.assertContains(response, 'Change password')
        self.assertContains(response, 'autocomplete="current-password"')
        self.assertNotContains(response, 'autofocus')

    def test_saving_billing_address_does_not_change_login_email(self):
        address = {
            'address_line_1': '123 Main Street', 'address_line_2': 'Apt 5',
            'city': 'Rabat', 'state': 'Rabat-Salé-Kénitra', 'country': 'Morocco',
        }
        response = self.client.post(self.url, {
            **self.profile_data, **address, 'email': 'new@example.com',
        }, follow=True)

        self.assertContains(response, 'Saved billing address')
        self.assertContains(response, 'value="settings@example.com" readonly')
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, 'settings@example.com')
        self.assertEqual({field: getattr(self.user, field) for field in address}, address)

    def test_profile_photo_is_resized_shown_and_can_be_replaced_or_removed(self):
        def jpeg_upload():
            with Image.new('RGB', (800, 400), 'blue') as image, BytesIO() as data:
                image.save(data, format='JPEG')
                return SimpleUploadedFile('photo.jpg', data.getvalue(), content_type='image/jpeg')

        with TemporaryDirectory() as media_root, self.settings(MEDIA_ROOT=media_root):
            response = self.client.post(self.url, {**self.profile_data, 'profile_picture': jpeg_upload()})
            self.assertRedirects(response, self.url)
            self.user.refresh_from_db()
            first_photo = self.user.profile_picture.name
            storage = self.user.profile_picture.storage
            with storage.open(first_photo) as photo, Image.open(photo) as image:
                self.assertEqual((image.format, image.size), ('PNG', (512, 256)))
            self.assertContains(self.client.get(self.url), f'src="{self.user.profile_picture.url}"')
            self.assertContains(self.client.get(reverse('home')), f'src="{self.user.profile_picture.url}"')

            bad_upload = SimpleUploadedFile('bad.png', b'not an image', content_type='image/png')
            response = self.client.post(self.url, {**self.profile_data, 'profile_picture': bad_upload})
            self.assertIn('profile_picture', response.context['profile_form'].errors)
            self.user.refresh_from_db()
            self.assertEqual(self.user.profile_picture.name, first_photo)

            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(self.url, {**self.profile_data, 'profile_picture': jpeg_upload()})
            self.user.refresh_from_db()
            second_photo = self.user.profile_picture.name
            self.assertNotEqual(second_photo, first_photo)
            self.assertFalse(storage.exists(first_photo))

            with self.captureOnCommitCallbacks(execute=True):
                self.client.post(self.url, {**self.profile_data, 'profile_picture-clear': 'on'})
            self.user.refresh_from_db()
            self.assertFalse(self.user.profile_picture)
            self.assertFalse(storage.exists(second_photo))


class AccountNavigationTests(TestCase):
    def test_signed_in_customers_can_open_returns_from_the_account_menu(self):
        returns_url = reverse('accounts:returns')
        self.assertNotContains(self.client.get(reverse('home')), f'href="{returns_url}"')
        user = get_user_model().objects.create(username='returns-user', email='returns@example.com')
        self.client.force_login(user)

        self.assertContains(
            self.client.get(reverse('home')), f'class="dropdown-item" href="{returns_url}"',
        )
        self.assertContains(self.client.get(returns_url), 'No orders are eligible for a return right now.')
