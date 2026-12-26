from django.db.models import Sum
from .models import CartItem
from .services import get_cart

# cart_counter: This context processor is used to count the number of items in the cart
# It returns the number of items in the cart and shows it in the admin panel
def cart_counter(request):
    # Initialize the cart count to 0
    cart_count = 0
    # If the request path starts with /admin, return the cart count
    if request.path.startswith('/admin'):
        # Return the cart count
        return {'cart_count': cart_count}

    cart = get_cart(request)
    if cart:
        cart_count = (
            CartItem.objects.filter(cart=cart, is_active=True).aggregate(total=Sum('quantity'))['total']
            or 0
        )

    return {'cart_count': cart_count}
