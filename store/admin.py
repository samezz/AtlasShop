from django.contrib import admin
from django.utils.html import format_html

from .models import Product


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

# Register your models here. We pass the Product model and the ProductAdmin class to the register function.
admin.site.register(Product, ProductAdmin)
