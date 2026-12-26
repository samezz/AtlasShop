import secrets
import string
from decimal import Decimal, ROUND_HALF_UP

from django.conf import settings
from django.db import transaction
from django.urls import reverse
from stripe import StripeClient, StripeError

from carts.services import clear_carts
from store.inventory import InsufficientStock, adjust_stock

from .emails import send_order_received_email
from .models import Order, OrderProduct, Payment


def money(value):
    return Decimal(str(value)).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)


def cents(value):
    return int((money(value) * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def stripe_client():
    if not settings.STRIPE_SECRET_KEY:
        raise StripeError('Stripe is not configured.')
    return StripeClient(settings.STRIPE_SECRET_KEY)


def create_order_from_checkout(request, billing, cart_items, tax, grand_total):
    order = Order.objects.create(
        user=request.user,
        first_name=billing['first_name'],
        last_name=billing['last_name'],
        phone=billing['phone'],
        email=billing['email'],
        address_line_1=billing['address_line_1'],
        address_line_2=billing['address_line_2'],
        country=billing['country'],
        state=billing['state'],
        city=billing['city'],
        order_note=billing['order_note'],
        order_total=money(grand_total),
        tax=money(tax),
        ip=request.META.get('REMOTE_ADDR', ''),
        cart_id=request.session.session_key or '',
        is_ordered=False,
    )
    for item in cart_items:
        OrderProduct.objects.create(
            order=order,
            user=request.user,
            product=item.product,
            product_name=item.product.product_name,
            color=item.display_color,
            size=item.display_size,
            quantity=item.quantity,
            product_price=money(item.product.price),
            ordered=False,
        )
    return order


def _integration_identifier():
    suffix = ''.join(secrets.choice(string.ascii_lowercase) for _ in range(8))
    return f'atlasshop_hosted_checkout_{suffix}'


def create_stripe_checkout_session(request, order, cart_items, tax):
    line_items = []
    for item in cart_items:
        name = item.product.product_name
        details = [part for part in (item.display_size, item.display_color) if part]
        if details:
            name = f'{name} ({", ".join(details)})'
        line_items.append(
            {
                'quantity': item.quantity,
                'price_data': {
                    'currency': 'usd',
                    'unit_amount': cents(item.product.price),
                    'product_data': {'name': name},
                },
            }
        )
    if money(tax) > 0:
        line_items.append(
            {
                'quantity': 1,
                'price_data': {
                    'currency': 'usd',
                    'unit_amount': cents(tax),
                    'product_data': {'name': 'Tax'},
                },
            }
        )

    success_url = request.build_absolute_uri(reverse('orders:complete'))
    cancel_url = request.build_absolute_uri(reverse('orders:cancel'))
    session = stripe_client().v1.checkout.sessions.create(
        {
            'mode': 'payment',
            'customer_email': order.email,
            'client_reference_id': order.order_number,
            'success_url': f'{success_url}?session_id={{CHECKOUT_SESSION_ID}}',
            'cancel_url': cancel_url,
            'line_items': line_items,
            'metadata': {
                'order_id': str(order.pk),
                'order_number': order.order_number,
            },
            'integration_identifier': _integration_identifier(),
        }
    )
    order.stripe_session_id = session.id
    order.save(update_fields=['stripe_session_id', 'updated_at'])
    return session


def _clear_cart(order):
    clear_carts(cart_id=order.cart_id, user=order.user)


@transaction.atomic
def fulfill_order(order, payment_id, payment_method, payment_status):
    order = Order.objects.select_for_update().get(pk=order.pk)
    if order.is_ordered:
        return order

    order_items = list(order.order_products.all())
    status = Order.STATUS_CONFIRMED if payment_status == 'Completed' else Order.STATUS_PENDING
    try:
        adjust_stock(order_items)
    except InsufficientStock:
        if payment_method != 'stripe' or payment_status != 'Completed':
            raise
        # A hosted payment can finish after another order takes the last units.
        # Keep the paid order visible for manual resolution without deducting partial stock.
        status = Order.STATUS_STOCK_ISSUE

    payment, _created = Payment.objects.get_or_create(
        payment_id=payment_id,
        defaults={
            'user': order.user,
            'payment_method': payment_method,
            'amount_paid': order.order_total,
            'status': payment_status,
        },
    )
    if payment.status != payment_status:
        payment.status = payment_status
        payment.save(update_fields=['status'])

    order.payment = payment
    order.is_ordered = True
    order.status = status
    order.save(update_fields=['payment', 'is_ordered', 'status', 'updated_at'])

    for item in order_items:
        item.payment = payment
        item.ordered = True
        item.save(update_fields=['payment', 'ordered', 'updated_at'])

    _clear_cart(order)
    transaction.on_commit(lambda: send_order_received_email(order, order_items), robust=True)
    return order


def _stripe_metadata(session):
    metadata = getattr(session, 'metadata', None)
    if not metadata:
        return {}
    if hasattr(metadata, 'to_dict'):
        return metadata.to_dict()
    return dict(metadata)


def fulfill_stripe_session(session):
    if session.payment_status == 'unpaid':
        return None
    order_id = _stripe_metadata(session).get('order_id')
    order = None
    if order_id:
        order = Order.objects.filter(pk=order_id).first()
    if order is None and session.id:
        order = Order.objects.filter(stripe_session_id=session.id).first()
    if order is None:
        return None
    payment_id = session.payment_intent or session.id
    return fulfill_order(order, str(payment_id), 'stripe', 'Completed')


def mark_stripe_payment_failed(session):
    order = Order.objects.filter(stripe_session_id=session.id).first()
    if order is None or order.is_ordered:
        return
    payment_id = session.payment_intent or session.id
    Payment.objects.update_or_create(
        payment_id=str(payment_id),
        defaults={
            'user': order.user,
            'payment_method': 'stripe',
            'amount_paid': order.order_total,
            'status': 'Failed',
        },
    )
