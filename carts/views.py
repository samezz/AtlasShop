from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from store.models import Product
from .models import Cart, CartItem

# _cart_id: This function is used to get the cart id from the session
def _cart_id(request):
    cart_id = request.session.session_key
    # If the cart id is not found, create a new session
    if not cart_id:
        request.session.create()
        cart_id = request.session.session_key
    # Return the cart id
    return cart_id

# _get_or_create_cart: This function is used to get the cart object from the database
# If the cart object is not found, create a new cart object
def _get_or_create_cart(request):
    cart, _created = Cart.objects.get_or_create(cart_id=_cart_id(request))
    return cart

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
        # Session key is used to store the cart items in the session
        cart_obj = Cart.objects.get(cart_id=_cart_id(request))
        # Get the cart items from the database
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

    # Calculate the tax of the cart items with 2% tax
    tax = (2 * total) / 100
    # Calculate the grand total of the cart items
    grand_total = total + tax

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

    cart_obj = _get_or_create_cart(request)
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
    cart_obj = get_object_or_404(Cart, cart_id=_cart_id(request))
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
    cart_obj = get_object_or_404(Cart, cart_id=_cart_id(request))
    # Get the cart item from the database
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
    cart_obj = get_object_or_404(Cart, cart_id=_cart_id(request))
    # Get the cart item from the database
    cart_item = get_object_or_404(CartItem, id=item_id, cart=cart_obj)
    product_name = cart_item.product.product_name
    # Delete the cart item
    cart_item.delete()
    # Return a success message and redirect to the cart page
    messages.success(request, f'{product_name} removed from your cart.')
    # Return a success message and redirect to the cart page
    return redirect('carts:cart')
