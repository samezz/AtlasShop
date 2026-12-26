from django.conf import settings
from django.db import models
from category.models import Category


class VariationManager(models.Manager):
    def colors(self):
        return super().filter(variation_category='color', is_active=True)

    def sizes(self):
        return super().filter(variation_category='size', is_active=True)


VARIATION_CATEGORY_CHOICES = (
    ('color', 'color'),
    ('size', 'size'),
)


# Create your models here.
class Product(models.Model):
    product_name = models.CharField(max_length=200, unique=True)
    slug = models.SlugField(max_length=200, unique=True)
    description = models.TextField(max_length=500, blank=True)
    price = models.IntegerField()
    colors = models.CharField(
        max_length=255,
        blank=True,
        help_text='Comma-separated colors offered for this product, e.g. Indigo, Black',
    )
    sizes = models.CharField(
        max_length=255,
        blank=True,
        help_text='Comma-separated sizes, e.g. S, M, L or 8, 9, 10 for shoes',
    )
    images = models.ImageField(upload_to='photos/products')
    stock = models.IntegerField()
    is_available = models.BooleanField(default=True)
    category = models.ForeignKey(Category, on_delete=models.CASCADE)
    seller = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        blank=True,
        null=True,
        related_name='selling_products',
    )
    created_date = models.DateTimeField(auto_now_add=True)
    modified_date = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.product_name

    @staticmethod
    def _comma_separated_list(value):
        if not value:
            return []
        return [part.strip() for part in value.split(',') if part.strip()]

    @property
    def color_list(self):
        values = list(
            self.variation_set.colors().order_by('id').values_list('variation_value', flat=True)
        )
        if values:
            return values
        return Product._comma_separated_list(self.colors)

    @property
    def size_list(self):
        values = list(
            self.variation_set.sizes().order_by('id').values_list('variation_value', flat=True)
        )
        if values:
            return values
        return Product._comma_separated_list(self.sizes)


class Variation(models.Model):
    product = models.ForeignKey(Product, on_delete=models.CASCADE)
    variation_category = models.CharField(max_length=100, choices=VARIATION_CATEGORY_CHOICES)
    variation_value = models.CharField(max_length=100)
    is_active = models.BooleanField(default=True)
    created_date = models.DateTimeField(auto_now=True)

    objects = VariationManager()

    class Meta:
        unique_together = ('product', 'variation_category', 'variation_value')
        ordering = ('product__product_name', 'variation_category', 'id')

    def __str__(self):
        return self.variation_value