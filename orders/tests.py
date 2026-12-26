from smtplib import SMTPException
from types import SimpleNamespace
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core import mail
from django.db import transaction
from django.test import TestCase
from django.urls import reverse

from carts.models import Cart, CartItem
from category.models import Category
from store.admin import ProductAdmin
from store.inventory import InsufficientStock
from store.models import Product

from .models import Order, OrderProduct, Payment, with_units_sold
from .payments import fulfill_order, fulfill_stripe_session


class OrderCheckoutTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.seller = get_user_model().objects.create(
            username='seller', email='seller@example.com', is_active=True,
            is_staff=True, is_superuser=True,
        )
        cls.buyer = get_user_model().objects.create(
            username='buyer', email='buyer@example.com', is_active=True,
        )
        category = Category.objects.create(name='Clothing', slug='clothing')
        cls.jeans = Product.objects.create(
            product_name='Jeans', slug='jeans', price=20, stock=5,
            category=category, seller=cls.seller,
        )
        cls.shirt = Product.objects.create(
            product_name='Shirt', slug='shirt', price=10, stock=2,
            category=category, seller=cls.seller,
        )

    def _billing(self):
        return {
            'first_name': 'Test',
            'last_name': 'Buyer',
            'phone': '5550199',
            'email': self.buyer.email,
            'address_line_1': '123 Main Street',
            'city': 'Rabat',
            'state': 'Rabat',
            'country': 'Morocco',
        }

    def _checkout_cart(self, **quantities):
        self.client.force_login(self.buyer)
        cart = Cart.objects.create(cart_id=self.client.session.session_key, user=self.buyer)
        for size, quantity in quantities.items():
            CartItem.objects.create(cart=cart, product=self.jeans, size=size, quantity=quantity)
        return cart

    def _order(self, *lines):
        order = Order.objects.create(user=self.buyer, order_total=40, tax=0, **self._billing())
        for product, quantity in lines:
            OrderProduct.objects.create(
                order=order, product=product, product_name=product.product_name,
                quantity=quantity, product_price=product.price,
            )
        return order

    def _assert_inventory(self, product, *, stock, sold):
        current = with_units_sold(Product.objects.all()).get(pk=product.pk)
        self.assertEqual((current.stock, current.units_sold), (stock, sold))

    def test_cod_checkout_deducts_combined_variants_once_and_shows_inventory(self):
        cart = self._checkout_cart(M=2, L=3)
        review_url = reverse('carts:checkout_review')
        response = self.client.post(
            reverse('carts:checkout'), {**self._billing(), 'email': 'checkout@example.com'},
        )
        self.assertRedirects(response, review_url)
        self._assert_inventory(self.jeans, stock=5, sold=0)

        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(review_url)
            self.assertEqual(len(mail.outbox), 0)
        order = Order.objects.get()
        self.assertRedirects(
            response, f"{reverse('orders:complete')}?order_number={order.order_number}",
        )
        receipt, = mail.outbox
        self.assertEqual(receipt.to, ['checkout@example.com'])
        self.assertIn(order.order_number, receipt.subject)
        self.assertIn('Jeans, size M × 2: $40.00', receipt.body)
        self.assertIn('Payment is due on delivery.', receipt.body)
        self.assertIn('Tax: $2.00', receipt.body)
        self.assertIn('Order total: $102.00 USD', receipt.body)
        self.assertFalse(cart.cart_items.exists())
        fulfill_order(order, order.payment.payment_id, 'cash_on_delivery', 'Pending')
        self._assert_inventory(self.jeans, stock=0, sold=5)

        self.client.force_login(self.seller)
        response = self.client.get(reverse('accounts:selling_items'))
        self.assertContains(response, 'Stock left')
        self.assertContains(response, 'Units sold')
        self.assertContains(response, 'Out of stock')
        self.assertContains(response, '<td>5</td>', html=True)
        response = self.client.get(reverse('admin:store_product_changelist'))
        self.assertContains(response, 'Stock left')
        self.assertContains(response, 'Units sold')
        products = {product.pk: product for product in response.context['cl'].result_list}
        self.assertEqual(products[self.jeans.pk].units_sold, 5)
        self.assertEqual(products[self.shirt.pk].units_sold, 0)

    def test_checkout_validates_the_receipt_email_before_review(self):
        self._checkout_cart(M=1)
        response = self.client.post(
            reverse('carts:checkout'), {**self._billing(), 'email': 'buyer@'},
        )
        self.assertContains(response, 'Please enter a valid email address.')
        self.assertNotIn('checkout_billing', self.client.session)

    def test_review_rechecks_combined_variant_quantities_after_inventory_changes(self):
        cart = self._checkout_cart(M=2, L=3)
        review_url = reverse('carts:checkout_review')
        self.assertRedirects(self.client.post(reverse('carts:checkout'), self._billing()), review_url)
        Product.objects.filter(pk=self.jeans.pk).update(stock=4)

        response = self.client.post(review_url, follow=True)
        self.assertContains(response, 'Only 4 of Jeans available.')
        self.assertFalse(Order.objects.exists())
        self.assertEqual(cart.cart_items.count(), 2)

    def test_cod_shortage_rolls_back_all_stock_and_payment_changes(self):
        order = self._order((self.jeans, 3), (self.shirt, 3))
        with self.assertRaisesMessage(InsufficientStock, 'Only 2 of Shirt available.'):
            fulfill_order(order, 'COD-test', 'cash_on_delivery', 'Pending')

        order.refresh_from_db()
        self.assertFalse(order.is_ordered)
        self.assertFalse(Payment.objects.exists())
        self._assert_inventory(self.jeans, stock=5, sold=0)
        self._assert_inventory(self.shirt, stock=2, sold=0)

    def test_editing_product_visibility_does_not_overwrite_stock_from_a_sale(self):
        edited_product = Product.objects.get(pk=self.jeans.pk)
        order = self._order((self.jeans, 3))
        fulfill_order(order, 'COD-test', 'cash_on_delivery', 'Pending')

        edited_product.is_available = False
        form = SimpleNamespace(changed_data=['is_available'])
        ProductAdmin(Product, admin.site).save_model(None, edited_product, form, change=True)

        edited_product.refresh_from_db()
        self.assertFalse(edited_product.is_available)
        self._assert_inventory(self.jeans, stock=2, sold=3)

    def test_cancel_restores_stock_once_and_admin_cannot_reopen_without_stock(self):
        order = self._order((self.jeans, 3))
        order = fulfill_order(order, 'COD-test', 'cash_on_delivery', 'Pending')
        order.apply_status(Order.STATUS_CANCELLED)
        order.apply_status(Order.STATUS_CANCELLED)
        self._assert_inventory(self.jeans, stock=5, sold=0)

        Product.objects.filter(pk=self.jeans.pk).update(stock=2)
        self.client.force_login(self.seller)
        url = reverse('admin:orders_order_change', args=[order.pk])
        change_page = self.client.get(url)
        formset = change_page.context['inline_admin_formsets'][0].formset
        data = {
            formset.management_form.add_prefix(field): value
            for field, value in formset.management_form.initial.items()
        }
        data.update({
            'status': Order.STATUS_CONFIRMED,
            '_save': 'Save',
            formset.forms[0].add_prefix('id'): order.order_products.get().pk,
        })
        response = self.client.post(url, data, follow=True)
        self.assertContains(response, 'Only 2 of Jeans available.')
        order.refresh_from_db()
        self.assertEqual(order.status, Order.STATUS_CANCELLED)
        self._assert_inventory(self.jeans, stock=2, sold=0)

    def test_paid_stripe_order_deducts_stock_and_sends_one_receipt(self):
        order = self._order((self.jeans, 3))
        session = SimpleNamespace(
            id='cs_test_order', payment_status='unpaid', payment_intent='pi_test_order',
            metadata={'order_id': str(order.pk)},
        )

        with self.captureOnCommitCallbacks(execute=True):
            self.assertIsNone(fulfill_stripe_session(session))
        self.assertEqual(len(mail.outbox), 0)

        session.payment_status = 'paid'
        with self.captureOnCommitCallbacks(execute=True):
            self.assertEqual(fulfill_stripe_session(session).status, Order.STATUS_CONFIRMED)
            self.assertEqual(fulfill_stripe_session(session).status, Order.STATUS_CONFIRMED)
        receipt, = mail.outbox
        self.assertIn('Payment method: Stripe', receipt.body)
        self.assertIn('Your payment was received.', receipt.body)
        self.assertEqual(Payment.objects.count(), 1)
        self._assert_inventory(self.jeans, stock=2, sold=3)

    def test_rolled_back_order_does_not_send_a_receipt(self):
        order = self._order((self.jeans, 3))
        with self.captureOnCommitCallbacks(execute=True):
            with transaction.atomic():
                fulfill_order(order, 'COD-test', 'cash_on_delivery', 'Pending')
                transaction.set_rollback(True)
        self.assertEqual(len(mail.outbox), 0)
        order.refresh_from_db()
        self.assertFalse(order.is_ordered)

    def test_receipt_delivery_error_does_not_undo_order_or_stock_changes(self):
        order = self._order((self.jeans, 3))
        with (
            patch('orders.emails.send_mail', side_effect=SMTPException('SMTP unavailable')),
            self.assertLogs('django.test', level='ERROR') as logs,
            self.captureOnCommitCallbacks(execute=True),
        ):
            fulfill_order(order, 'COD-test', 'cash_on_delivery', 'Pending')
        self.assertIn('SMTP unavailable', '\n'.join(logs.output))
        order.refresh_from_db()
        self.assertTrue(order.is_ordered)
        self._assert_inventory(self.jeans, stock=2, sold=3)

    def test_stripe_payment_with_shortage_is_visible_and_can_be_resolved(self):
        order = self._order((self.jeans, 3), (self.shirt, 3))
        session = SimpleNamespace(
            id='cs_test_order', payment_status='paid', payment_intent='pi_test_order',
            metadata={'order_id': str(order.pk)},
        )

        with self.captureOnCommitCallbacks(execute=True):
            order = fulfill_stripe_session(session)
        self.assertEqual(order.status, Order.STATUS_STOCK_ISSUE)
        self.assertEqual(order.payment.status, 'Completed')
        receipt, = mail.outbox
        self.assertIn('Your order is on hold for review.', receipt.body)
        self._assert_inventory(self.jeans, stock=5, sold=0)
        self._assert_inventory(self.shirt, stock=2, sold=0)

        self.client.force_login(self.buyer)
        response = self.client.get(reverse('orders:complete'), {'order_number': order.order_number})
        self.assertContains(response, 'Your order is on hold for review.')

        Product.objects.filter(pk=self.shirt.pk).update(stock=3)
        order.apply_status(Order.STATUS_CONFIRMED)
        self.assertEqual(fulfill_stripe_session(session).status, Order.STATUS_CONFIRMED)
        self.assertEqual(Payment.objects.count(), 1)
        self._assert_inventory(self.jeans, stock=2, sold=3)
        self._assert_inventory(self.shirt, stock=0, sold=3)

    def test_invoice_is_available_after_checkout_and_uses_saved_order_prices(self):
        self._checkout_cart(M=2)
        self.client.post(reverse('carts:checkout'), self._billing())
        confirmation = self.client.post(reverse('carts:checkout_review'), follow=True)
        order = Order.objects.get()
        invoice_url = reverse('orders:invoice', args=[order.order_number])
        self.assertContains(confirmation, f'href="{invoice_url}"')
        detail_url = reverse('accounts:order_detail', args=[order.order_number])
        self.assertContains(self.client.get(detail_url), f'href="{invoice_url}"')

        Product.objects.filter(pk=self.jeans.pk).update(product_name='Renamed jeans', price=100)
        response = self.client.get(invoice_url)
        self.assertContains(response, f'INV-{order.order_number}')
        self.assertContains(response, 'Due on delivery')
        self.assertContains(response, '123 Main Street')
        self.assertContains(response, 'Size: M')
        self.assertContains(response, '$20.00')
        self.assertContains(response, '$40.00', count=2)
        self.assertContains(response, '$0.80')
        self.assertContains(response, '$40.80')
        self.assertNotContains(response, 'Renamed jeans')
        self.assertIn('private', response.headers['Cache-Control'])
        self.assertIn('no-store', response.headers['Cache-Control'])

        order.apply_status(Order.STATUS_DELIVERED)
        response = self.client.get(invoice_url)
        self.assertContains(response, f'INV-{order.order_number}')
        self.assertContains(response, 'Payment received')
        self.assertNotContains(response, 'Due on delivery')

    def test_invoice_is_private_and_not_available_for_unfinished_orders(self):
        placed = fulfill_order(self._order((self.jeans, 2)), 'pi_invoice', 'stripe', 'Completed')
        draft = self._order((self.shirt, 1))
        invoice_url = reverse('orders:invoice', args=[placed.order_number])
        draft_url = reverse('orders:invoice', args=[draft.order_number])

        response = self.client.get(invoice_url)
        self.assertRedirects(
            response, f"{reverse('accounts:login')}?next={invoice_url}", fetch_redirect_response=False,
        )
        self.client.force_login(self.seller)
        self.assertEqual(self.client.get(invoice_url).status_code, 404)

        self.client.force_login(self.buyer)
        self.assertEqual(self.client.get(draft_url).status_code, 404)
        self.assertNotContains(
            self.client.get(reverse('orders:complete'), {'order_number': draft.order_number}),
            'View invoice',
        )
        response = self.client.get(invoice_url)
        self.assertContains(response, 'Stripe')
        self.assertContains(response, 'Payment received')
