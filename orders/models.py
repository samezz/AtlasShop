from django.conf import settings
from django.db import models, transaction
from django.db.models import Q, Sum

from store.inventory import adjust_stock
from store.models import Product


# Payment: This model is used to store the payment information
class Payment(models.Model):
    # PAYMENT_METHOD_CHOICES: This is a tuple of the payment methods
    PAYMENT_METHOD_CHOICES = (
        ('cash_on_delivery', 'Cash on Delivery'),
        ('stripe', 'Stripe'),
    )
    PAYMENT_STATUS_CHOICES = (
        ('Pending', 'Pending'),
        ('Completed', 'Completed'),
        ('Failed', 'Failed'),
    )

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    payment_id = models.CharField(max_length=255, unique=True)
    payment_method = models.CharField(max_length=50, choices=PAYMENT_METHOD_CHOICES)
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=PAYMENT_STATUS_CHOICES, default='Pending')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ('-created_at',)

    def __str__(self):
        return self.payment_id


class Order(models.Model):
    STATUS_PENDING = 'Pending'
    STATUS_CONFIRMED = 'Confirmed'
    STATUS_SHIPPED = 'Shipped'
    STATUS_OUT_FOR_DELIVERY = 'Out for delivery'
    STATUS_DELIVERED = 'Delivered'
    STATUS_CANCELLED = 'Cancelled'
    STATUS_STOCK_ISSUE = 'Stock issue'
    STATUSES_WITHOUT_STOCK = (STATUS_CANCELLED, STATUS_STOCK_ISSUE)
    STATUS_CHOICES = (
        (STATUS_PENDING, 'Pending'),
        (STATUS_CONFIRMED, 'Confirmed'),
        (STATUS_SHIPPED, 'Shipped'),
        (STATUS_OUT_FOR_DELIVERY, 'Out for delivery'),
        (STATUS_DELIVERED, 'Delivered'),
        (STATUS_CANCELLED, 'Cancelled'),
        (STATUS_STOCK_ISSUE, 'Stock issue'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='orders',
    )
    payment = models.ForeignKey(
        Payment,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='orders',
    )
    order_number = models.CharField(max_length=20, unique=True, blank=True, null=True)
    cart_id = models.CharField(max_length=250, blank=True)
    stripe_session_id = models.CharField(max_length=255, blank=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    phone = models.CharField(max_length=50)
    email = models.EmailField(max_length=100)
    address_line_1 = models.CharField(max_length=100)
    address_line_2 = models.CharField(max_length=100, blank=True)
    country = models.CharField(max_length=50)
    state = models.CharField(max_length=50)
    city = models.CharField(max_length=50)
    order_note = models.TextField(blank=True)
    order_total = models.DecimalField(max_digits=10, decimal_places=2)
    tax = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default=STATUS_PENDING)
    ip = models.CharField(max_length=45, blank=True)
    is_ordered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)
        if not self.order_number:
            self.order_number = f'{self.created_at.strftime("%Y%m%d")}{self.pk}'
            super().save(update_fields=['order_number'])

    def full_name(self):
        return f'{self.first_name} {self.last_name}'.strip()

    def full_address(self):
        parts = [self.address_line_1, self.address_line_2, self.city, self.state, self.country]
        return ', '.join(part for part in parts if part)

    def can_request_return(self):
        if not self.is_ordered or self.status != self.STATUS_DELIVERED:
            return False
        return not self.return_requests.exists()

    @transaction.atomic
    def apply_status(self, new_status):
        valid_statuses = {choice[0] for choice in self.STATUS_CHOICES}
        if new_status not in valid_statuses:
            raise ValueError(f'Unknown order status: {new_status}')

        order = Order.objects.select_for_update().get(pk=self.pk)
        old_status = order.status
        if old_status == new_status:
            self.status = new_status
            return order

        had_stock = old_status not in self.STATUSES_WITHOUT_STOCK
        needs_stock = new_status not in self.STATUSES_WITHOUT_STOCK
        if order.is_ordered and had_stock != needs_stock:
            adjust_stock(order.order_products.filter(ordered=True), restore=had_stock)

        order.status = new_status
        order.save(update_fields=['status', 'updated_at'])

        payment = order.payment
        if (
            new_status == self.STATUS_DELIVERED
            and payment is not None
            and payment.payment_method == 'cash_on_delivery'
            and payment.status == 'Pending'
        ):
            payment.status = 'Completed'
            payment.save(update_fields=['status'])

        self.status = order.status
        return order

    def __str__(self):
        return self.order_number or f'Order {self.pk}'


class OrderProduct(models.Model):
    order = models.ForeignKey(Order, on_delete=models.CASCADE, related_name='order_products')
    payment = models.ForeignKey(
        Payment,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='order_products',
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        related_name='order_products',
    )
    product = models.ForeignKey(Product, on_delete=models.PROTECT, related_name='order_products')
    product_name = models.CharField(max_length=200)
    color = models.CharField(max_length=50, blank=True)
    size = models.CharField(max_length=50, blank=True)
    quantity = models.PositiveIntegerField()
    product_price = models.DecimalField(max_digits=10, decimal_places=2)
    ordered = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('id',)

    def sub_total(self):
        return self.product_price * self.quantity

    def __str__(self):
        return self.product_name


def with_units_sold(products):
    return products.annotate(
        units_sold=Sum(
            'order_products__quantity',
            filter=Q(order_products__ordered=True, order_products__order__is_ordered=True)
            & ~Q(order_products__order__status__in=Order.STATUSES_WITHOUT_STOCK),
            default=0,
        ),
    )


class ReturnRequest(models.Model):
    STATUS_CHOICES = (
        ('Requested', 'Requested'),
        ('Approved', 'Approved'),
        ('Rejected', 'Rejected'),
        ('Refunded', 'Refunded'),
    )

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='return_requests',
    )
    order = models.ForeignKey(
        Order,
        on_delete=models.CASCADE,
        related_name='return_requests',
    )
    reason = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='Requested')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)
        constraints = [
            models.UniqueConstraint(fields=['order'], name='unique_return_request_per_order'),
        ]

    def __str__(self):
        return f'Return for {self.order}'
