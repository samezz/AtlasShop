from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from store.models import Product, ProductReview


Status = ProductReview.Status
REVIEWERS = ('Alex', 'Nora', 'Maya', 'Sam')
SAMPLE_REVIEWS = {
    'atx-jeans': (
        (5, Status.PUBLISHED, 'Comfortable through the waist and true to size.'),
        (4, Status.PUBLISHED, 'Good fit and sturdy denim. A little long for me.'),
        (3, Status.PENDING, 'The color is nice, but the denim feels stiffer than I expected.'),
        (1, Status.REJECTED, 'Irrelevant comment for testing the rejection workflow.'),
    ),
    'pink-hoodie': (
        (5, Status.PUBLISHED, 'Soft on the inside, and the color looks just like the photos.'),
        (3, Status.PUBLISHED, 'Comfortable, but the sleeves run a little short.'),
        (5, Status.PUBLISHED, 'My usual size leaves enough room to layer a T-shirt underneath.'),
        (4, Status.PENDING, 'Cozy and easy to layer. I would size up for a looser fit.'),
    ),
    'olive-utility-shirt': (
        (4, Status.PUBLISHED, 'Nice olive shade. It works well as a light overshirt.'),
        (5, Status.PUBLISHED, 'The pockets are useful and the fabric feels sturdy.'),
        (3, Status.PUBLISHED, 'Good material, but the shoulders fit narrower than expected.'),
        (4, Status.PENDING, 'Fits well over a tee. The fabric is heavier than I expected.'),
    ),
}


class Command(BaseCommand):
    help = 'Seed clearly labeled sample reviews for the AtlasShop development catalog.'

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError('Sample reviews can only be seeded in development.')

        products = Product.objects.filter(is_available=True, slug__in=SAMPLE_REVIEWS).in_bulk(field_name='slug')
        if not products:
            raise CommandError('No matching catalog products found. Load the sample products first.')

        authors = [self._sample_author(position, name) for position, name in enumerate(REVIEWERS, start=1)]
        created_count = 0
        existing_count = 0
        for slug, samples in SAMPLE_REVIEWS.items():
            if slug not in products:
                self.stdout.write(f'Skipping {slug}: not in the available catalog.')
                continue
            for author, (rating, status, comment) in zip(authors, samples, strict=True):
                _, created = ProductReview.objects.get_or_create(
                    product=products[slug],
                    user=author,
                    defaults={'rating': rating, 'status': status, 'comment': comment, 'is_demo': True},
                )
                if created:
                    created_count += 1
                else:
                    existing_count += 1

        self.stdout.write(self.style.SUCCESS(
            f'{created_count} sample reviews created across {len(products)} products; '
            f'{existing_count} existing reviews left unchanged.'
        ))

    def _sample_author(self, position, first_name):
        identifier = f'atlas-review-demo-{position}'
        email = f'{identifier}@example.invalid'
        author, _ = get_user_model().objects.get_or_create(
            username=identifier,
            defaults={
                'first_name': first_name,
                'last_name': 'Sample',
                'email': email,
                'is_active': False,
                'password': make_password(None),
            },
        )
        if author.email != email or author.is_active or author.has_usable_password():
            raise CommandError(f'The sample username {identifier} is already in use.')
        return author
