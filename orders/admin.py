from django.contrib import admin, messages
from django.db.models import Prefetch
from django.shortcuts import redirect
from django.utils.html import format_html, format_html_join

from store.inventory import InsufficientStock

from .models import Order, OrderProduct, Payment, ReturnRequest


def _order_product_thumbnail(item):
    if not item.product.images:
        return format_html(
            '<span class="atlas-admin-order-thumbnail" role="img" aria-label="No photo for {}">—</span>',
            item.product_name,
        )
    return format_html(
        '<img class="atlas-admin-order-thumbnail" src="{}" alt="{}" width="36" height="36" loading="lazy">',
        item.product.images.url,
        item.product_name,
    )


class OrderProductImageMixin:
    @admin.display(description='Photo')
    def product_thumbnail(self, obj):
        return _order_product_thumbnail(obj)


class OrderProductInline(OrderProductImageMixin, admin.TabularInline):
    model = OrderProduct
    extra = 0
    readonly_fields = (
        'product_thumbnail',
        'user',
        'payment',
        'product',
        'product_name',
        'color',
        'size',
        'quantity',
        'product_price',
        'ordered',
        'created_at',
    )
    can_delete = False

    def get_queryset(self, request):
        return super().get_queryset(request).select_related('product')

    def has_add_permission(self, request, obj=None):
        return False


class PaymentAdmin(admin.ModelAdmin):
    list_display = ('payment_id', 'user', 'payment_method', 'amount_paid', 'status', 'created_at')
    list_filter = ('payment_method', 'status', 'created_at')
    search_fields = ('payment_id', 'user__email', 'user__first_name', 'user__last_name')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)


def _update_order_status(modeladmin, request, queryset, status):
    for order in queryset:
        try:
            order.apply_status(status)
        except InsufficientStock as exc:
            modeladmin.message_user(request, f'Order {order}: {exc}', level=messages.ERROR)


@admin.action(description='Mark selected orders as Confirmed')
def mark_confirmed(modeladmin, request, queryset):
    _update_order_status(modeladmin, request, queryset, Order.STATUS_CONFIRMED)


@admin.action(description='Mark selected orders as Shipped')
def mark_shipped(modeladmin, request, queryset):
    _update_order_status(modeladmin, request, queryset, Order.STATUS_SHIPPED)


@admin.action(description='Mark selected orders as Out for delivery')
def mark_out_for_delivery(modeladmin, request, queryset):
    _update_order_status(modeladmin, request, queryset, Order.STATUS_OUT_FOR_DELIVERY)


@admin.action(description='Mark selected orders as Delivered')
def mark_delivered(modeladmin, request, queryset):
    _update_order_status(modeladmin, request, queryset, Order.STATUS_DELIVERED)


@admin.action(description='Mark selected orders as Cancelled')
def mark_cancelled(modeladmin, request, queryset):
    _update_order_status(modeladmin, request, queryset, Order.STATUS_CANCELLED)


class OrderAdmin(admin.ModelAdmin):
    list_display = (
        'order_number',
        'product_thumbnails',
        'full_name',
        'email',
        'payment_method',
        'payment_status',
        'order_total',
        'status',
        'created_at',
    )
    list_display_links = ('order_number',)
    list_filter = ('status', 'payment__payment_method', 'payment__status', 'created_at')
    search_fields = ('order_number', 'first_name', 'last_name', 'email', 'phone')
    list_editable = ('status',)
    readonly_fields = (
        'order_number',
        'user',
        'payment',
        'first_name',
        'last_name',
        'phone',
        'email',
        'address_line_1',
        'address_line_2',
        'country',
        'state',
        'city',
        'order_note',
        'order_total',
        'tax',
        'ip',
        'is_ordered',
        'cart_id',
        'stripe_session_id',
        'created_at',
        'updated_at',
    )
    fieldsets = (
        ('Treat order', {
            'fields': ('order_number', 'status', 'created_at', 'updated_at'),
        }),
        ('Customer', {
            'fields': ('user', 'first_name', 'last_name', 'email', 'phone'),
        }),
        ('Delivery', {
            'fields': (
                'address_line_1',
                'address_line_2',
                'city',
                'state',
                'country',
                'order_note',
            ),
        }),
        ('Payment', {
            'fields': ('payment', 'order_total', 'tax', 'is_ordered', 'stripe_session_id'),
        }),
    )
    date_hierarchy = 'created_at'
    inlines = (OrderProductInline,)
    ordering = ('-created_at',)
    actions = (
        mark_confirmed,
        mark_shipped,
        mark_out_for_delivery,
        mark_delivered,
        mark_cancelled,
    )

    def get_queryset(self, request):
        return (
            super().get_queryset(request).filter(is_ordered=True).select_related('payment', 'user')
            .prefetch_related(Prefetch('order_products', queryset=OrderProduct.objects.select_related('product')))
        )

    @admin.display(description='Product photos')
    def product_thumbnails(self, obj):
        products = list({item.product_id: item for item in obj.order_products.all()}.values())
        if not products:
            return '—'
        thumbnails = format_html_join('', '{}', ((_order_product_thumbnail(item),) for item in products[:3]))
        remaining = len(products) - 3
        if remaining > 0:
            return format_html(
                '<div class="atlas-admin-order-thumbnails">{}<span title="More products in this order">+{}</span></div>',
                thumbnails,
                remaining,
            )
        return format_html('<div class="atlas-admin-order-thumbnails">{}</div>', thumbnails)

    def has_add_permission(self, request):
        return False

    def has_delete_permission(self, request, obj=None):
        return False

    def changeform_view(self, request, object_id=None, form_url='', extra_context=None):
        try:
            return super().changeform_view(request, object_id, form_url, extra_context)
        except InsufficientStock as exc:
            self.message_user(request, str(exc), level=messages.ERROR)
            return redirect(request.path)

    def changelist_view(self, request, extra_context=None):
        try:
            return super().changelist_view(request, extra_context)
        except InsufficientStock as exc:
            self.message_user(request, str(exc), level=messages.ERROR)
            return redirect(request.get_full_path())

    @admin.display(description='Payment', ordering='payment__payment_method')
    def payment_method(self, obj):
        if obj.payment is None:
            return '—'
        return obj.payment.get_payment_method_display()

    @admin.display(description='Payment status', ordering='payment__status')
    def payment_status(self, obj):
        if obj.payment is None:
            return '—'
        return obj.payment.status

    def save_model(self, request, obj, form, change):
        if change and 'status' in form.changed_data:
            new_status = obj.status
            previous = Order.objects.get(pk=obj.pk)
            previous.apply_status(new_status)
            obj.status = previous.status
            obj.refresh_from_db()
            return
        super().save_model(request, obj, form, change)


class OrderProductAdmin(OrderProductImageMixin, admin.ModelAdmin):
    list_display = (
        'order',
        'product_thumbnail',
        'product_name',
        'color',
        'size',
        'quantity',
        'product_price',
        'ordered',
        'created_at',
    )
    list_filter = ('ordered', 'created_at')
    list_select_related = ('order', 'product')
    readonly_fields = ('product_thumbnail',)
    search_fields = ('order__order_number', 'product_name', 'color', 'size')

    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return False

    def has_delete_permission(self, request, obj=None):
        return False


class ReturnRequestAdmin(admin.ModelAdmin):
    list_display = ('order', 'user', 'status', 'created_at', 'updated_at')
    list_filter = ('status', 'created_at')
    list_editable = ('status',)
    search_fields = ('order__order_number', 'user__email', 'reason')
    readonly_fields = ('created_at', 'updated_at')
    ordering = ('-created_at',)


admin.site.register(Payment, PaymentAdmin)
admin.site.register(Order, OrderAdmin)
admin.site.register(OrderProduct, OrderProductAdmin)
admin.site.register(ReturnRequest, ReturnRequestAdmin)
