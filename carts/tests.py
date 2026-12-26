from urllib.parse import urlsplit

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase
from django.urls import reverse

from category.models import Category
from orders.models import Order, ReturnRequest
from store.models import Product


class StorefrontJourneyTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name='Jackets', slug='jackets')
        cls.product = Product.objects.create(
            category=category, product_name='Test Jacket', slug='test-jacket', price=40, stock=3,
        )

    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)

    def _post(self, url, data=None):
        return self.client.post(url, {
            **(data or {}), 'csrfmiddlewaretoken': self.client.cookies['csrftoken'].value,
        })

    def test_guest_cart_survives_signup_and_checkout_then_can_request_return(self):
        product_url = reverse('store:product_detail', args=[self.product.slug])
        self.assertContains(self.client.get(product_url), 'Test Jacket')
        self.assertRedirects(
            self._post(reverse('carts:add_cart', args=[self.product.pk])),
            reverse('carts:cart'),
        )

        register_url = reverse('accounts:register')
        self.client.get(register_url)
        password = 'Test-only garment checkout 42!'
        email = 'buyer@example.test'
        login_url = reverse('accounts:login')
        self.assertRedirects(self._post(register_url, {
            'first_name': 'Demo', 'last_name': 'Buyer', 'username': 'demo-buyer',
            'email': email, 'password1': password, 'password2': password,
        }), login_url)
        buyer = get_user_model().objects.get(email=email)
        self.assertFalse(buyer.is_active)
        activation = next(line for line in mail.outbox[0].body.splitlines() if line.startswith('http://testserver/'))
        self.assertRedirects(self.client.get(urlsplit(activation).path), login_url)
        self.assertRedirects(self._post(login_url, {'email': email, 'password': password}), reverse('home'))
        self.assertContains(self.client.get(reverse('carts:cart')), 'Test Jacket')

        checkout_url = reverse('carts:checkout')
        review_url = reverse('carts:checkout_review')
        billing = {
            'first_name': 'Demo', 'last_name': 'Buyer', 'phone': '5550199', 'email': email,
            'address_line_1': '123 Test Street', 'city': 'Stockholm', 'state': 'Stockholm', 'country': 'Sweden',
        }
        self.assertRedirects(self._post(checkout_url, billing), review_url)
        self.assertContains(self.client.get(review_url), '123 Test Street')
        with self.captureOnCommitCallbacks(execute=True):
            completed = self._post(review_url)
        order = Order.objects.get(user=buyer)
        self.assertRedirects(completed, f"{reverse('orders:complete')}?order_number={order.order_number}")
        self.assertEqual(len(mail.outbox), 2)
        self.assertEqual(mail.outbox[1].to, [email])
        self.assertIn(order.order_number, mail.outbox[1].subject)
        self.product.refresh_from_db()
        self.assertEqual(self.product.stock, 2)
        self.assertContains(self.client.get(reverse('orders:invoice', args=[order.order_number])), 'Test Jacket')

        order.apply_status(Order.STATUS_DELIVERED)
        returns_url = reverse('accounts:returns')
        self.assertContains(self.client.get(returns_url), order.order_number)
        self.assertRedirects(
            self._post(reverse('accounts:request_return', args=[order.order_number]), {'reason': 'Wrong fit'}),
            returns_url,
        )
        self.assertEqual(ReturnRequest.objects.get(order=order).status, 'Requested')
