from django import forms
from django.contrib import admin
from django.utils.html import format_html

from orders.models import with_units_sold

from .models import Product, ProductGallery, ProductReview, Variation


class GalleryPhotoPreview:
    @admin.display(description='Preview')
    def photo_preview(self, obj):
        if not obj.image:
            return '—'
        return format_html(
            '<img src="{}" alt="Gallery photo" width="64" height="48" style="object-fit:contain">',
            obj.image.url,
        )


class ProductGalleryInline(GalleryPhotoPreview, admin.TabularInline):
    model = ProductGallery
    verbose_name = 'gallery photo'
    verbose_name_plural = 'gallery photos'
    fields = ('image', 'photo_preview')
    readonly_fields = ('photo_preview',)
    extra = 1


class ProductAdmin(admin.ModelAdmin):
    list_display = (
        'image_thumb',
        'product_name',
        'price',
        'colors',
        'sizes',
        'stock_left',
        'units_sold',
        'category',
        'seller',
        'modified_date',
        'is_available',
    )
    search_fields = ('product_name', 'colors', 'sizes', 'seller__email')
    list_filter = ('category', 'is_available', 'seller')
    list_editable = ('is_available',)
    list_display_links = ('image_thumb', 'product_name',)
    prepopulated_fields = {'slug': ('product_name',)}
    inlines = (ProductGalleryInline,)

    def get_queryset(self, request):
        return with_units_sold(super().get_queryset(request))

    def save_model(self, request, obj, form, change):
        if not change:
            super().save_model(request, obj, form, change)
        elif form.changed_data:
            obj.save(update_fields=[*form.changed_data, 'modified_date'])

    @admin.display(description='Stock left', ordering='stock')
    def stock_left(self, obj):
        return obj.stock

    @admin.display(description='Units sold', ordering='units_sold')
    def units_sold(self, obj):
        return obj.units_sold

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


class ProductReviewModerationForm(forms.ModelForm):
    review_version = forms.CharField(widget=forms.HiddenInput)

    class Meta:
        model = ProductReview
        fields = ('status', 'review_version')
        help_texts = {'status': 'Choose Published to approve this review or Rejected to keep it private.'}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance.pk:
            self.initial['review_version'] = self.instance.updated_at.isoformat()

    def clean(self):
        cleaned_data = super().clean()
        version = cleaned_data.get('review_version')
        if self.instance.pk and version and version != self.instance.updated_at.isoformat():
            raise forms.ValidationError('The buyer edited this review. Read the updated review before saving.')
        return cleaned_data


@admin.register(ProductReview)
class ProductReviewAdmin(admin.ModelAdmin):
    form = ProductReviewModerationForm
    readonly_fields = ('product', 'user', 'rating', 'comment', 'is_demo', 'updated_at')
    fields = (*readonly_fields, 'status', 'review_version')
    list_display = ('product', 'user', 'rating', 'status', 'updated_at')
    list_filter = ('status', 'rating', 'is_demo')
    search_fields = ('product__product_name', 'user__email', 'comment')
    list_select_related = ('product', 'user')

    def has_add_permission(self, request):
        return False

    def get_queryset(self, request):
        reviews = super().get_queryset(request)
        if (
            request.method == 'POST'
            and request.resolver_match
            and request.resolver_match.url_name == 'store_productreview_change'
        ):
            # Keep the version checked by the form stable while saving the moderation decision.
            return reviews.select_for_update()
        return reviews

    def save_model(self, request, obj, form, change):
        obj.save(update_fields=['status'])


# Register your models here. We pass the Product model and the ProductAdmin class to the register function.
admin.site.register(Product, ProductAdmin)
admin.site.register(Variation, VariationAdmin)


@admin.register(ProductGallery)
class ProductGalleryAdmin(GalleryPhotoPreview, admin.ModelAdmin):
    list_display = ('product', 'photo_preview')
    list_filter = ('product',)
    search_fields = ('product__product_name',)
    list_display_links = ('product', 'photo_preview')
    list_select_related = ('product',)