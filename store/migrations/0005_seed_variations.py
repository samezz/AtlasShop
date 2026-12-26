from django.db import migrations


def _split_values(value):
    if not value:
        return []
    return [part.strip() for part in value.split(',') if part.strip()]


def seed_variations(apps, schema_editor):
    Product = apps.get_model('store', 'Product')
    Variation = apps.get_model('store', 'Variation')

    for product in Product.objects.all():
        for color in _split_values(product.colors):
            Variation.objects.get_or_create(
                product=product,
                variation_category='color',
                variation_value=color,
                defaults={'is_active': True},
            )
        for size in _split_values(product.sizes):
            Variation.objects.get_or_create(
                product=product,
                variation_category='size',
                variation_value=size,
                defaults={'is_active': True},
            )


def unseed_variations(apps, schema_editor):
    Variation = apps.get_model('store', 'Variation')
    Variation.objects.all().delete()


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0004_variation'),
    ]

    operations = [
        migrations.RunPython(seed_variations, unseed_variations),
    ]
