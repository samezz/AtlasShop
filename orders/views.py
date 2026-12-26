from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_safe
from stripe import SignatureVerificationError, StripeError

from .models import Order
from .payments import (
    fulfill_stripe_session,
    mark_stripe_payment_failed,
    stripe_client,
)


@login_required(login_url='accounts:login')
def order_complete(request):
    session_id = request.GET.get('session_id', '').strip()
    order_number = request.GET.get('order_number', '').strip()
    order = None

    if session_id:
        order = Order.objects.filter(stripe_session_id=session_id, user=request.user).first()
        try:
            session = stripe_client().v1.checkout.sessions.retrieve(session_id)
        except StripeError:
            messages.error(request, 'We could not confirm this Stripe payment.')
            return redirect('carts:checkout')
        if session.payment_status != 'unpaid':
            fulfill_stripe_session(session)
            if order is None:
                order = Order.objects.filter(stripe_session_id=session_id, user=request.user).first()
        elif order is None:
            messages.error(request, 'This Stripe payment is not complete yet.')
            return redirect('carts:checkout')
    elif order_number:
        order = Order.objects.filter(order_number=order_number, user=request.user).first()

    if order is None:
        messages.error(request, 'Order not found.')
        return redirect('store:store')

    order = Order.objects.select_related('payment').get(pk=order.pk)
    request.session.pop('checkout_billing', None)
    return render(
        request,
        'orders/order_complete.html',
        {
            'order': order,
            'order_products': order.order_products.all(),
        },
    )


@never_cache
@login_required(login_url='accounts:login')
@require_safe
def order_invoice(request, order_number):
    order = get_object_or_404(
        Order.objects.select_related('payment'),
        order_number=order_number,
        user=request.user,
        is_ordered=True,
    )
    return render(request, 'orders/invoice.html', {
        'order': order,
        'order_products': order.order_products.all(),
        'subtotal': order.order_total - order.tax,
    })


@login_required(login_url='accounts:login')
def order_cancel(request):
    messages.info(request, 'Stripe checkout was cancelled. Your cart and billing details are still saved.')
    return redirect('carts:checkout_review')


@csrf_exempt
@require_POST
def stripe_webhook(request):
    payload = request.body
    signature = request.META.get('HTTP_STRIPE_SIGNATURE', '')
    if not settings.STRIPE_WEBHOOK_SECRET:
        return HttpResponseBadRequest('Webhook secret is not configured.')
    try:
        event = stripe_client().construct_event(
            payload,
            signature,
            settings.STRIPE_WEBHOOK_SECRET,
        )
    except (ValueError, SignatureVerificationError):
        return HttpResponseBadRequest('Invalid Stripe webhook.')

    session = event.data.object
    if event.type in {
        'checkout.session.completed',
        'checkout.session.async_payment_succeeded',
    }:
        fulfill_stripe_session(session)
    elif event.type == 'checkout.session.async_payment_failed':
        mark_stripe_payment_failed(session)

    return HttpResponse(status=200)
