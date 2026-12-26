from django.core.mail import send_mail
from django.template.loader import render_to_string


def send_order_received_email(order, order_items):
    message = render_to_string(
        'orders/order_received_email.txt',
        {'order': order, 'order_items': order_items},
    )
    send_mail(
        f'AtlasShop received your order #{order.order_number}',
        message,
        None,
        [order.email],
    )
