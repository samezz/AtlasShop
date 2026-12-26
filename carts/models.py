from django.conf import settings
from django.db import models
from store.models import Product

# Create your models here.
class Cart(models.Model):
    cart_id = models.CharField(max_length=250, blank=True)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='carts',
    )
    date_added = models.DateField(auto_now_add=True)

    def __str__(self):
        return self.cart_id or f'Cart {self.pk}'

class CartItem(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    cart = models.ForeignKey(Cart, on_delete=models.CASCADE, related_name='cart_items')
    quantity = models.IntegerField()
    is_active = models.BooleanField(default=True)
    color = models.CharField(max_length=50, blank=True)
    size = models.CharField(max_length=50, blank=True)

    def sub_total(self):
        return self.product.price * self.quantity

    @property
    def display_color(self):
        if self.color:
            return self.color
        colors = self.product.color_list
        return colors[0] if colors else ''

    @property
    def display_size(self):
        if self.size:
            return self.size
        sizes = self.product.size_list
        return sizes[0] if sizes else ''

    def __str__(self):
        return self.product.product_name