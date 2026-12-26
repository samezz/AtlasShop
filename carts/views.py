from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST
from stripe import StripeError

from orders.payments import (
    create_order_from_checkout,
    create_stripe_checkout_session,
    fulfill_order,
)
from store.inventory import InsufficientStock, stock_errors
from store.models import Product

from .models import Cart, CartItem
from .services import get_cart, get_or_create_cart

# _cart_items: This function is used to get the cart items from the database
# It filters the cart items by the cart object, the is_active field, and the product is_available field
# It selects the product and the product category
# It orders the cart items by the id
def _cart_items(cart):
    return (
        CartItem.objects.filter(cart=cart, is_active=True, product__is_available=True)
        .select_related('product', 'product__category')
        .order_by('id')
    )

# cart: This view is used to display the cart page
# It gets the cart object from the database
# It gets the cart items from the database
# It calculates the total and the quantity of the cart items
# It returns the cart page with the cart items, the total, the quantity, and the grand total
def cart(request):
    cart_items = []
    total = 0
    quantity = 0
    tax = 0
    grand_total = 0

    try:
        cart_obj = get_cart(request)
        if cart_obj is None:
            raise Cart.DoesNotExist
        cart_items = list(_cart_items(cart_obj))
        # Calculate the total and the quantity of the cart items
        for item in cart_items:
            # Calculate the sub total of the cart item
            total += item.sub_total()
            # Calculate the quantity of the cart item
            quantity += item.quantity
    except Cart.DoesNotExist:
        # If the cart object is not found, pass
        pass

    total, quantity, tax, grand_total = _cart_totals(cart_items)

    # Return the cart page with the cart items, the total, the quantity, and the grand total
    return render(
        request,
        'store/cart.html',
        {
            'cart_items': cart_items,
            'total': total,
            'quantity': quantity,
            'tax': tax,
            'grand_total': grand_total,
        },
    )

def _chosen_option(posted_value, options):
    posted_value = (posted_value or '').strip()
    if not options:
        return ''
    if posted_value in options:
        return posted_value
    return options[0]


def _product_quantity_in_cart(cart, product):
    return sum(
        CartItem.objects.filter(cart=cart, product=product, is_active=True).values_list('quantity', flat=True)
    )


# add_cart: This view is used to add a product to the cart
@require_POST
def add_cart(request, product_id):
    # Get the product object from the database
    product = get_object_or_404(Product, id=product_id, is_available=True)
    # If the product is out of stock, return an error message and redirect to the product detail page
    if product.stock < 1:
        messages.error(request, f'{product.product_name} is out of stock.')
        return redirect('store:product_detail', product_slug=product.slug)

    color = _chosen_option(request.POST.get('color'), product.color_list)
    size = _chosen_option(request.POST.get('size'), product.size_list)

    cart_obj = get_or_create_cart(request)
    # Get the cart item from the database
    cart_item = CartItem.objects.filter(
        product=product,
        cart=cart_obj,
        color=color,
        size=size,
    ).first()
    if not cart_item:
        cart_item = CartItem.objects.filter(
            product=product,
            cart=cart_obj,
            color='',
            size='',
        ).first()
        if cart_item:
            cart_item.color = color
            cart_item.size = size

    if _product_quantity_in_cart(cart_obj, product) >= product.stock:
        messages.warning(request, f'Only {product.stock} of {product.product_name} available.')
        return redirect('carts:cart')

    if cart_item:
        # Add the quantity of the cart item
        cart_item.quantity += 1
        # Set the is_active field to True
        cart_item.is_active = True
        # Save the cart item
        cart_item.save()
    else:
        # Create a new cart item
        CartItem.objects.create(
            product=product,
            cart=cart_obj,
            quantity=1,
            is_active=True,
            color=color,
            size=size,
        )
        # Return a success message and redirect to the cart page
        messages.success(request, f'{product.product_name} added to your cart.')
    # Return a success message and redirect to the cart page
    return redirect('carts:cart')


@require_POST
def increase_cart(request, item_id):
    cart_obj = get_cart(request)
    if cart_obj is None:
        return redirect('carts:cart')
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart_obj, is_active=True)
    product = cart_item.product

    if _product_quantity_in_cart(cart_obj, product) >= product.stock:
        messages.warning(request, f'Only {product.stock} of {product.product_name} available.')
        return redirect('carts:cart')

    cart_item.quantity += 1
    cart_item.save()
    return redirect('carts:cart')


# remove_cart: This view is used to remove a product from the cart
@require_POST
def remove_cart(request, item_id):
    # Get the cart object from the database
    cart_obj = get_cart(request)
    if cart_obj is None:
        return redirect('carts:cart')
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart_obj)

    if cart_item.quantity > 1:
        # Subtract the quantity of the cart item
        cart_item.quantity -= 1
        # Save the cart item
        cart_item.save()
    else:
        # Delete the cart item
        cart_item.delete()

    # Return a success message and redirect to the cart page
    return redirect('carts:cart')

# remove_cart_item: This view is used to remove a product from the cart
@require_POST
def remove_cart_item(request, item_id):
    # Get the cart object from the database
    cart_obj = get_cart(request)
    if cart_obj is None:
        return redirect('carts:cart')
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart_obj)
    product_name = cart_item.product.product_name
    # Delete the cart item
    cart_item.delete()
    # Return a success message and redirect to the cart page
    messages.success(request, f'{product_name} removed from your cart.')
    # Return a success message and redirect to the cart page
    return redirect('carts:cart')

def _cart_totals(cart_items):
    total = 0
    quantity = 0
    for item in cart_items:
        total += item.sub_total()
        quantity += item.quantity
    tax = (2 * total) / 100
    grand_total = total + tax
    return total, quantity, tax, grand_total


def _checkout_cart_items(request):
    cart_obj = get_cart(request)
    if cart_obj is None:
        return []
    return list(_cart_items(cart_obj))


CHECKOUT_BILLING_SESSION_KEY = 'checkout_billing'


def _default_billing(request):
    user = request.user
    return {
        'first_name': (user.first_name or '').strip(),
        'last_name': (user.last_name or '').strip(),
        'email': (user.email or '').strip(),
        'phone': (user.phone_number or '').strip(),
        'address_line_1': '',
        'address_line_2': '',
        'country': '',
        'state': '',
        'city': '',
        'order_note': '',
        'payment_method': 'cash_on_delivery',
    }


def _billing_from_mapping(source, fallback=None):
    fallback = fallback or {}
    payment_method = source.get('payment_method') or fallback.get('payment_method') or 'cash_on_delivery'
    if payment_method not in {'cash_on_delivery', 'stripe'}:
        payment_method = 'cash_on_delivery'
    billing = {}
    for field in (
        'first_name',
        'last_name',
        'email',
        'phone',
        'address_line_1',
        'address_line_2',
        'country',
        'state',
        'city',
        'order_note',
    ):
        billing[field] = (source.get(field) or fallback.get(field) or '').strip()
    billing['payment_method'] = payment_method
    return billing


def _saved_billing(request):
    saved = request.session.get(CHECKOUT_BILLING_SESSION_KEY)
    if isinstance(saved, dict):
        return _billing_from_mapping(saved, _default_billing(request))
    return None


def _store_billing(request, billing):
    request.session[CHECKOUT_BILLING_SESSION_KEY] = billing
    request.session.modified = True


def _clear_billing(request):
    request.session.pop(CHECKOUT_BILLING_SESSION_KEY, None)


def _payment_method_label(payment_method):
    if payment_method == 'stripe':
        return 'Stripe'
    return 'Cash on Delivery'


def _billing_errors(billing):
    errors = []
    required_fields = (
        ('first_name', 'First name is required.'),
        ('last_name', 'Last name is required.'),
        ('email', 'Email is required.'),
        ('phone', 'Phone is required.'),
        ('address_line_1', 'Address is required.'),
        ('country', 'Country is required.'),
        ('state', 'State is required.'),
        ('city', 'City is required.'),
    )
    for field, message in required_fields:
        if not billing[field]:
            errors.append(message)
    if billing['email']:
        try:
            validate_email(billing['email'])
        except ValidationError:
            errors.append('Please enter a valid email address.')
    return errors


def _checkout_context(cart_items, billing, form_errors=None):
    total, quantity, tax, grand_total = _cart_totals(cart_items)
    return {
        'cart_items': cart_items,
        'total': total,
        'quantity': quantity,
        'tax': tax,
        'grand_total': grand_total,
        'billing': billing,
        'form_errors': form_errors or [],
        'payment_method_label': _payment_method_label(billing['payment_method']),
    }


def _place_order(request, billing, cart_items, tax, grand_total):
    if billing['payment_method'] == 'stripe':
        order = create_order_from_checkout(request, billing, cart_items, tax, grand_total)
        try:
            session = create_stripe_checkout_session(
                request,
                order,
                cart_items,
                tax,
            )
        except StripeError:
            messages.error(request, 'Stripe checkout could not be started. Please try again.')
            return redirect('carts:checkout_review')
        return redirect(session.url)

    try:
        with transaction.atomic():
            order = create_order_from_checkout(request, billing, cart_items, tax, grand_total)
            fulfill_order(order, f'COD-{order.order_number}', 'cash_on_delivery', 'Pending')
    except InsufficientStock as exc:
        messages.error(request, str(exc))
        return redirect('carts:cart')

    _clear_billing(request)
    return redirect(f"{reverse('orders:complete')}?order_number={order.order_number}")


@login_required(login_url='accounts:login')
def checkout(request):
    cart_items = _checkout_cart_items(request)
    if not cart_items:
        messages.info(request, 'Your cart is empty.')
        return redirect('carts:cart')

    billing = _saved_billing(request) or _default_billing(request)
    form_errors = []

    if request.method == 'POST':
        billing = _billing_from_mapping(request.POST, _default_billing(request))
        form_errors = _billing_errors(billing)
        if not form_errors:
            form_errors = stock_errors(cart_items)
        if not form_errors:
            _store_billing(request, billing)
            return redirect('carts:checkout_review')

    return render(
        request,
        'store/checkout.html',
        _checkout_context(cart_items, billing, form_errors),
    )


@login_required(login_url='accounts:login')
def checkout_review(request):
    cart_items = _checkout_cart_items(request)
    if not cart_items:
        messages.info(request, 'Your cart is empty.')
        return redirect('carts:cart')

    billing = _saved_billing(request)
    if billing is None:
        messages.info(request, 'Enter your billing details before reviewing the order.')
        return redirect('carts:checkout')

    form_errors = _billing_errors(billing)
    if form_errors:
        return redirect('carts:checkout')

    if request.method == 'POST':
        stock_issues = stock_errors(cart_items)
        if stock_issues:
            for error in stock_issues:
                messages.error(request, error)
            return redirect('carts:cart')
        _, _, tax, grand_total = _cart_totals(cart_items)
        return _place_order(request, billing, cart_items, tax, grand_total)

    return render(
        request,
        'store/checkout_review.html',
        _checkout_context(cart_items, billing),
    )
