from django.contrib import admin
from django.utils.html import format_html

from .models import Category


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', 'cat_image_thumb')
    list_display_links = ('name',)
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name', 'description')
    list_per_page = 20

    @admin.display(description='Image')
    def cat_image_thumb(self, obj):
        if obj.cat_image:
            return format_html(
                '<img src="{}" width="48" height="48" style="object-fit: cover; border-radius: 6px;" />',
                obj.cat_image.url,
            )
        return '—'