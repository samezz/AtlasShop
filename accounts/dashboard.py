from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from orders.models import Order, OrderProduct, Payment, ReturnRequest, with_units_sold
from store.models import Product

from .forms import AccountPasswordChangeForm, ProfileForm, ReturnRequestForm
from .models import Account


def _ordered_orders(user):
    return Order.objects.filter(user=user, is_ordered=True).select_related('payment')


@login_required(login_url='accounts:login')
def dashboard(request):
    orders = _ordered_orders(request.user)
    return render(
        request,
        'accounts/dashboard.html',
        {
            'dashboard_section': 'orders',
            'orders': orders,
        },
    )


@login_required(login_url='accounts:login')
def order_detail(request, order_number):
    order = get_object_or_404(
        _ordered_orders(request.user),
        order_number=order_number,
    )
    return render(
        request,
        'accounts/order_detail.html',
        {
            'dashboard_section': 'orders',
            'order': order,
            'order_products': order.order_products.select_related('product'),
            'return_request': order.return_requests.first(),
            'return_form': ReturnRequestForm(),
        },
    )


@login_required(login_url='accounts:login')
def transactions(request):
    payments = Payment.objects.filter(user=request.user).prefetch_related('orders')
    return render(
        request,
        'accounts/transactions.html',
        {
            'dashboard_section': 'transactions',
            'payments': payments,
        },
    )


@login_required(login_url='accounts:login')
def returns(request):
    orders = _ordered_orders(request.user)
    return_requests = ReturnRequest.objects.filter(user=request.user).select_related('order')
    eligible_orders = [order for order in orders if order.can_request_return()]
    return render(
        request,
        'accounts/returns.html',
        {
            'dashboard_section': 'returns',
            'return_requests': return_requests,
            'eligible_orders': eligible_orders,
            'return_form': ReturnRequestForm(),
        },
    )


@login_required(login_url='accounts:login')
@require_POST
def request_return(request, order_number):
    order = get_object_or_404(
        Order,
        order_number=order_number,
        user=request.user,
        is_ordered=True,
    )
    if not order.can_request_return():
        messages.error(request, 'This order cannot be returned.')
        return redirect('accounts:returns')

    form = ReturnRequestForm(request.POST)
    if not form.is_valid():
        messages.error(request, 'Please tell us why you want to return this order.')
        return redirect('accounts:order_detail', order_number=order.order_number)

    ReturnRequest.objects.create(
        user=request.user,
        order=order,
        reason=form.cleaned_data['reason'],
    )
    messages.success(request, f'Return request submitted for order {order.order_number}.')
    return redirect('accounts:returns')


@login_required(login_url='accounts:login')
def settings_view(request):
    profile_form = ProfileForm(instance=request.user)
    password_form = AccountPasswordChangeForm(request.user)

    if request.method == 'POST':
        form_type = request.POST.get('form_type')
        if form_type == 'profile':
            with transaction.atomic():
                profile = Account.objects.select_for_update().get(pk=request.user.pk)
                previous_picture = profile.profile_picture
                profile_form = ProfileForm(request.POST, request.FILES, instance=profile)
                if profile_form.is_valid():
                    if profile_form.changed_data:
                        profile = profile_form.save(commit=False)
                        profile.save(update_fields=profile_form.changed_data)
                        if previous_picture and previous_picture.name != profile.profile_picture.name:
                            transaction.on_commit(
                                lambda: previous_picture.storage.delete(previous_picture.name), robust=True,
                            )
                    messages.success(request, 'Your account details have been updated.')
                    return redirect('accounts:settings')
        elif form_type == 'password':
            password_form = AccountPasswordChangeForm(request.user, request.POST)
            if password_form.is_valid():
                user = password_form.save()
                update_session_auth_hash(request, user)
                messages.success(request, 'Your password has been updated.')
                return redirect('accounts:settings')

    return render(
        request,
        'accounts/settings.html',
        {
            'dashboard_section': 'settings',
            'profile_form': profile_form,
            'password_form': password_form,
        },
    )


@login_required(login_url='accounts:login')
def selling_items(request):
    products = with_units_sold(
        Product.objects.filter(seller=request.user).select_related('category')
    )
    return render(
        request,
        'accounts/selling_items.html',
        {
            'dashboard_section': 'selling',
            'products': products,
        },
    )


@login_required(login_url='accounts:login')
def received_orders(request):
    order_ids = (
        OrderProduct.objects.filter(
            ordered=True,
            product__seller=request.user,
        )
        .values_list('order_id', flat=True)
        .distinct()
    )
    orders = (
        Order.objects.filter(id__in=order_ids, is_ordered=True)
        .select_related('payment', 'user')
        .prefetch_related('order_products__product')
    )
    received = []
    for order in orders:
        seller_items = [
            item for item in order.order_products.all()
            if item.product.seller_id == request.user.id
        ]
        received.append({'order': order, 'items': seller_items})
    return render(
        request,
        'accounts/received_orders.html',
        {
            'dashboard_section': 'received',
            'received_orders': received,
        },
    )
