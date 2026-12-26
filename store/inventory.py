from collections import Counter

from django.db import transaction
from django.db.models import F

from .models import Product


class InsufficientStock(Exception):
    pass


def _product_quantities(items):
    quantities = Counter()
    for item in items:
        quantities[item.product_id] += item.quantity
    return quantities


def _stock_message(product):
    return f'Only {max(product.stock, 0)} of {product.product_name} available.'


def stock_errors(items):
    products = {item.product_id: item.product for item in items}
    return [
        _stock_message(products[product_id])
        for product_id, quantity in _product_quantities(items).items()
        if quantity > products[product_id].stock
    ]


@transaction.atomic
def adjust_stock(items, *, restore=False):
    for product_id, quantity in sorted(_product_quantities(items).items()):
        products = Product.objects.filter(pk=product_id)
        if restore:
            products.update(stock=F('stock') + quantity)
        elif not products.filter(stock__gte=quantity).update(stock=F('stock') - quantity):
            raise InsufficientStock(_stock_message(products.get()))
