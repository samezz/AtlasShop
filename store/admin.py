from django.contrib import admin
from django.utils.html import format_html

from .models import Product, Variation


class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'image_thumb',
        'product_name',
        'price',
        'colors',
        'sizes',
        'stock',
        'category',
        'modified_date',
        'is_available',
    )
    search_fields = ('product_name', 'colors', 'sizes')
    list_filter = ('category', 'is_available')
    list_editable = ('is_available',)
    list_display_links = ('image_thumb', 'product_name',)
    prepopulated_fields = {'slug': ('product_name',)}

    @admin.display(description='Image')
    def image_thumb(self, obj):
        if not obj.images:
            return '—'
        return format_html(
            '<img src="{}" alt="" style="max-height:48px;max-width:64px;object-fit:contain;border-radius:4px;">',
            obj.images.url,
        )


class VariationAdmin(admin.ModelAdmin):
    list_display = ('product', 'variation_category', 'variation_value', 'is_active')
    list_editable = ('is_active',)
    list_filter = ('product', 'variation_category', 'variation_value')
    search_fields = ('product__product_name', 'variation_category', 'variation_value')
    list_display_links = ('product', 'variation_value')


# Register your models here. We pass the Product model and the ProductAdmin class to the register function.
admin.site.register(Product, ProductAdmin)
admin.site.register(Variation, VariationAdmin)
