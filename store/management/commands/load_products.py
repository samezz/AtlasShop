from django.conf import settings
from django.core.files import File
from django.core.management.base import BaseCommand
from django.utils.text import slugify

from category.models import Category
from store.models import Product, Variation

STATIC_PRODUCT_IMAGES = settings.BASE_DIR / 'atlasshop' / 'static' / 'images' / 'Products'

PRODUCTS = [
    {
        'product_name': 'ATX Jeans',
        'image': 'ATX-Jeans.jpg',
        'category_slug': 'jeans',
        'price': 89,
        'stock': 25,
        'description': 'Comfortable everyday denim with a modern fit.',
        'colors': 'Indigo, Black',
        'sizes': '30, 32, 34, 36',
    },
    {
        'product_name': 'Mavi Jeans',
        'image': 'Mavi_jeans.jpg',
        'category_slug': 'jeans',
        'price': 95,
        'stock': 18,
        'description': 'Classic Mavi denim in a deep indigo wash.',
        'colors': 'Dark Indigo, Blue',
        'sizes': '30, 32, 34, 36, 38',
    },
    {
        'product_name': 'Classic Fit Jeans',
        'image': 'image1.jpg',
        'category_slug': 'jeans',
        'price': 79,
        'stock': 30,
        'description': 'Relaxed classic fit for all-day wear.',
        'colors': 'Medium Blue, Stone',
        'sizes': '32, 34, 36, 38',
    },
    {
        'product_name': 'Slim Fit Jeans',
        'image': 'image2.jpg',
        'category_slug': 'jeans',
        'price': 82,
        'stock': 22,
        'description': 'Slim silhouette with stretch for easy movement.',
        'colors': 'Black, Gray',
        'sizes': '30, 32, 34',
    },
    {
        'product_name': 'Indigo Denim Jeans',
        'image': 'image13.jpg',
        'category_slug': 'jeans',
        'price': 85,
        'stock': 20,
        'description': 'Rich indigo wash with a tailored leg.',
        'colors': 'Indigo',
        'sizes': '32, 34, 36',
    },
    {
        'product_name': 'Blue Oxford Shirt',
        'image': 'Blue-Shirt.jpg',
        'category_slug': 'shirts',
        'price': 54,
        'stock': 40,
        'description': 'Light blue button-down, perfect for office or weekend.',
        'colors': 'Light Blue, White',
        'sizes': 'S, M, L, XL',
    },
    {
        'product_name': 'Wrangler Print Shirt',
        'image': 'Wrangler-Shirt.jpg',
        'category_slug': 'shirts',
        'price': 49,
        'stock': 35,
        'description': 'Short-sleeve patterned shirt with a casual look.',
        'colors': 'Navy Print, White',
        'sizes': 'S, M, L, XL',
    },
    {
        'product_name': 'Light Blue Dress Shirt',
        'image': 'shirt1.jpg',
        'category_slug': 'shirts',
        'price': 59,
        'stock': 30,
        'description': 'Light blue long-sleeve dress shirt with a clean button front.',
        'colors': 'Light Blue',
        'sizes': 'S, M, L, XL',
    },
    {
        'product_name': 'Gray Plaid Shirt',
        'image': 'shirt2.jpg',
        'category_slug': 'shirts',
        'price': 62,
        'stock': 28,
        'description': 'Gray and brown plaid shirt with a button-down collar.',
        'colors': 'Gray, Brown',
        'sizes': 'S, M, L, XL',
    },
    {
        'product_name': 'Cream Check Shirt',
        'image': 'shirt3.jpg',
        'category_slug': 'shirts',
        'price': 58,
        'stock': 32,
        'description': 'Cream check shirt with a fine grid pattern.',
        'colors': 'Cream, Brown',
        'sizes': 'S, M, L, XL',
    },
    {
        'product_name': 'Olive Utility Shirt',
        'image': 'shirt4.jpg',
        'category_slug': 'shirts',
        'price': 64,
        'stock': 24,
        'description': 'Olive long-sleeve shirt with chest pockets and metal buttons.',
        'colors': 'Olive',
        'sizes': 'S, M, L, XL',
    },
    {
        'product_name': 'Pink Hoodie',
        'image': 'shirt5.jpg',
        'category_slug': 'shirts',
        'price': 55,
        'stock': 26,
        'description': 'Soft pink hoodie with a kangaroo pocket and drawstring hood.',
        'colors': 'Pink',
        'sizes': 'S, M, L, XL',
    },
    {
        'product_name': 'Great Graphic T-Shirt',
        'image': 'Great-Tshirt.jpg',
        'category_slug': 't-shirts',
        'price': 32,
        'stock': 50,
        'description': 'Navy tee with bold front graphic.',
        'colors': 'Navy, Heather Gray',
        'sizes': 'S, M, L, XL, XXL',
    },
    {
        'product_name': 'US Polo Assn Jacket',
        'image': 'US-Polo-Assn_Jacket.jpg',
        'category_slug': 'jackets',
        'price': 129,
        'stock': 15,
        'description': 'Warm hooded jacket for cold weather.',
        'colors': 'Black, Olive',
        'sizes': 'S, M, L, XL',
    },
    {
        'product_name': 'Jordan True Flight',
        'image': 'jordan-true-flight-basketball-shoes.jpg',
        'category_slug': 'shoes',
        'price': 149,
        'stock': 12,
        'description': 'High-top basketball-inspired sneakers.',
        'colors': 'Black, White, Red',
        'sizes': '8, 9, 10, 11, 12',
    },
    {
        'product_name': 'Puma Ferrari Shoes',
        'image': 'Puma-Ferrari-Shoes.jpg',
        'category_slug': 'shoes',
        'price': 119,
        'stock': 14,
        'description': 'Low-profile motorsport-style sneakers.',
        'colors': 'Black, Rosso Corsa',
        'sizes': '8, 9, 10, 11',
    },
    {
        'product_name': 'Lee Classic Jeans',
        'image': 'lee-jeans.jpg',
        'category_slug': 'jeans',
        'price': 88,
        'stock': 24,
        'description': 'Timeless Lee denim with a straight leg and durable weave.',
        'colors': 'Indigo, Black',
        'sizes': '30, 32, 34, 36',
    },
    {
        'product_name': 'Blook Relaxed Jeans',
        'image': 'Blook-jeans.jpg',
        'category_slug': 'jeans',
        'price': 76,
        'stock': 28,
        'description': 'Relaxed-fit jeans with a soft wash for everyday comfort.',
        'colors': 'Light Blue, Medium Blue',
        'sizes': '32, 34, 36, 38',
    },
    {
        'product_name': "Levi's Trucker Jacket",
        'image': 'levis-jaket.jpg',
        'category_slug': 'jackets',
        'price': 135,
        'stock': 16,
        'description': 'Classic trucker jacket with button front and chest pockets.',
        'colors': 'Indigo, Black',
        'sizes': 'S, M, L, XL',
    },
    {
        'product_name': 'Nike Red Runners',
        'image': 'Nike-red.jpg',
        'category_slug': 'shoes',
        'price': 124,
        'stock': 18,
        'description': 'Lightweight trainers in bold red for street and gym.',
        'colors': 'Red, White',
        'sizes': '8, 9, 10, 11, 12',
    },
    {
        'product_name': 'Nike Black Runners',
        'image': 'nike-black.jpg',
        'category_slug': 'shoes',
        'price': 124,
        'stock': 20,
        'description': 'Versatile black Nike sneakers with cushioned sole.',
        'colors': 'Black, White',
        'sizes': '8, 9, 10, 11, 12',
    },
    {
        'product_name': 'Nike Orange Runners',
        'image': 'nike-orange.jpg',
        'category_slug': 'shoes',
        'price': 119,
        'stock': 15,
        'description': 'Bright orange accents on a supportive everyday runner.',
        'colors': 'Orange, Black',
        'sizes': '8, 9, 10, 11',
    },
    {
        'product_name': 'Nike Green Runners',
        'image': 'nike-green.jpg',
        'category_slug': 'shoes',
        'price': 119,
        'stock': 17,
        'description': 'Fresh green colorway with breathable mesh upper.',
        'colors': 'Green, White',
        'sizes': '8, 9, 10, 11, 12',
    },
    {
        'product_name': 'Nike Yellow Rose Runners',
        'image': 'nike-yellow-rose.jpg',
        'category_slug': 'shoes',
        'price': 122,
        'stock': 14,
        'description': 'Yellow and rose color block design for a standout look.',
        'colors': 'Yellow, Rose, White',
        'sizes': '8, 9, 10, 11',
    },
]


class Command(BaseCommand):
    help = 'Load sample products from atlasshop/static/images/Products into the database.'

    def handle(self, *args, **options):
        if not STATIC_PRODUCT_IMAGES.is_dir():
            self.stderr.write(self.style.ERROR(f'Image folder not found: {STATIC_PRODUCT_IMAGES}'))
            return

        created_count = 0
        updated_count = 0

        for row in PRODUCTS:
            category = Category.objects.filter(slug=row['category_slug']).first()
            if category is None:
                self.stderr.write(
                    self.style.WARNING(f"Skipping {row['product_name']}: no category '{row['category_slug']}'")
                )
                continue

            image_path = STATIC_PRODUCT_IMAGES / row['image']
            if not image_path.is_file():
                self.stderr.write(self.style.WARNING(f"Skipping {row['product_name']}: missing {row['image']}"))
                continue

            slug = slugify(row['product_name'])
            product, created = Product.objects.get_or_create(
                slug=slug,
                defaults={
                    'product_name': row['product_name'],
                    'description': row['description'],
                    'price': row['price'],
                    'colors': row.get('colors', ''),
                    'sizes': row.get('sizes', ''),
                    'stock': row['stock'],
                    'is_available': True,
                    'category': category,
                },
            )

            if not created:
                product.product_name = row['product_name']
                product.description = row['description']
                product.price = row['price']
                product.colors = row.get('colors', '')
                product.sizes = row.get('sizes', '')
                product.stock = row['stock']
                product.is_available = True
                product.category = category
                updated_count += 1
            else:
                created_count += 1

            with image_path.open('rb') as image_file:
                product.images.save(row['image'], File(image_file), save=True)

            for color in Product._comma_separated_list(row.get('colors', '')):
                Variation.objects.get_or_create(
                    product=product,
                    variation_category='color',
                    variation_value=color,
                    defaults={'is_active': True},
                )
            for size in Product._comma_separated_list(row.get('sizes', '')):
                Variation.objects.get_or_create(
                    product=product,
                    variation_category='size',
                    variation_value=size,
                    defaults={'is_active': True},
                )

        self.stdout.write(
            self.style.SUCCESS(
                f'Done: {created_count} created, {updated_count} updated ({len(PRODUCTS)} configured).'
            )
        )