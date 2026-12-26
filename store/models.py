from django.db import models
from category.models import Category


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
        return Product._comma_separated_list(self.colors)

    @property
    def size_list(self):
        return Product._comma_separated_list(self.sizes)