from django.contrib import admin

from .models import Cart, CartItem


class CartAdmin(admin.ModelAdmin):
    list_display = ('cart_id', 'date_added')
    list_filter = ('date_added',)
    search_fields = ('cart_id',)
    date_hierarchy = 'date_added'
    ordering = ('-date_added',)


class CartItemAdmin(admin.ModelAdmin):
    list_display = ('product', 'cart', 'color', 'size', 'quantity', 'is_active')
    list_editable = ('is_active',)
    list_filter = ('is_active',)
    search_fields = ('product__product_name', 'cart__cart_id', 'color', 'size')


admin.site.register(Cart, CartAdmin)
admin.site.register(CartItem, CartItemAdmin)
