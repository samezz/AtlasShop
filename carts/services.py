from django.db import transaction

from .models import Cart, CartItem


def cart_session_key(request):
    session_key = request.session.session_key
    if not session_key:
        request.session.create()
        session_key = request.session.session_key
    return session_key


def _user_cart(user):
    if user is None or not user.is_authenticated:
        return None
    return Cart.objects.filter(user=user).order_by('id').first()


def get_cart(request):
    if request.user.is_authenticated:
        cart = _user_cart(request.user)
        if cart:
            return cart
    session_key = request.session.session_key
    if not session_key:
        return None
    return Cart.objects.filter(cart_id=session_key, user__isnull=True).order_by('id').first()


def get_or_create_cart(request):
    session_key = cart_session_key(request)
    if request.user.is_authenticated:
        cart = _user_cart(request.user)
        if cart:
            if cart.cart_id != session_key:
                cart.cart_id = session_key
                cart.save(update_fields=['cart_id'])
            return cart
        cart = Cart.objects.filter(cart_id=session_key, user__isnull=True).order_by('id').first()
        if cart:
            cart.user = request.user
            cart.save(update_fields=['user'])
            return cart
        return Cart.objects.create(cart_id=session_key, user=request.user)

    cart = Cart.objects.filter(cart_id=session_key, user__isnull=True).order_by('id').first()
    if cart:
        return cart
    return Cart.objects.create(cart_id=session_key)


def _matching_item(cart, item):
    return CartItem.objects.filter(
        cart=cart,
        product=item.product,
        color=item.color,
        size=item.size,
    ).first()


def _merge_item(target_cart, item):
    existing = _matching_item(target_cart, item)
    stock = item.product.stock
    if existing:
        existing.quantity = min(existing.quantity + item.quantity, stock) if stock else existing.quantity + item.quantity
        existing.is_active = True
        existing.save(update_fields=['quantity', 'is_active'])
        item.delete()
        return
    if stock:
        item.quantity = min(item.quantity, stock)
    item.cart = target_cart
    item.save(update_fields=['cart', 'quantity'])


@transaction.atomic
def attach_cart_to_user(request, anonymous_cart_id):
    if not request.user.is_authenticated:
        return get_cart(request)

    user_cart = get_or_create_cart(request)
    if not anonymous_cart_id:
        return user_cart

    anonymous_cart = (
        Cart.objects.filter(cart_id=anonymous_cart_id)
        .exclude(pk=user_cart.pk)
        .order_by('id')
        .first()
    )
    if anonymous_cart is None:
        return user_cart
    if anonymous_cart.user_id and anonymous_cart.user_id != request.user.id:
        return user_cart

    for item in list(anonymous_cart.cart_items.select_related('product')):
        _merge_item(user_cart, item)
    anonymous_cart.delete()
    return user_cart


def clear_carts(*, cart_id='', user=None):
    carts = Cart.objects.none()
    if cart_id:
        carts = carts | Cart.objects.filter(cart_id=cart_id)
    if user is not None:
        carts = carts | Cart.objects.filter(user=user)
    CartItem.objects.filter(cart__in=carts.distinct()).delete()
