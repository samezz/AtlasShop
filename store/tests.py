from io import BytesIO, StringIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.core.management.base import CommandError
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image

from category.models import Category
from orders.models import Order, OrderProduct, Payment

from .models import Product, ProductGallery, ProductReview


class ProductGalleryTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        category = Category.objects.create(name='Clothing', slug='clothing')
        cls.product = Product.objects.create(
            category=category, product_name='Jeans', slug='jeans', price=20, stock=5,
            images='photos/products/jeans.png',
        )
        cls.other_product = Product.objects.create(
            category=category, product_name='Shirt', slug='shirt', price=10, stock=5,
        )
        cls.detail_url = reverse('store:product_detail', args=[cls.product.slug])

    def test_gallery_keeps_main_photo_first_and_only_shows_this_products_photos(self):
        front = ProductGallery.objects.create(product=self.product, image='store/products/front.png')
        back = ProductGallery.objects.create(product=self.product, image='store/products/back.png')
        unrelated = ProductGallery.objects.create(product=self.other_product, image='store/products/shirt.png')

        response = self.client.get(self.detail_url)

        self.assertEqual(response.context['gallery_images'], [self.product.images, front.image, back.image])
        self.assertContains(response, f'href="{self.product.images.url}" data-gallery-main')
        self.assertContains(response, 'data-gallery-thumb aria-current="true"', count=1)
        self.assertContains(response, 'data-gallery-thumb', count=3)
        self.assertNotContains(response, unrelated.image.url)
        self.assertContains(response, 'js/product-gallery.js')

    def test_single_or_missing_photo_does_not_render_thumbnail_navigation(self):
        other_url = reverse('store:product_detail', args=[self.other_product.slug])
        self.assertContains(self.client.get(other_url), 'atlas-product-no-image')
        self.assertNotContains(self.client.get(self.detail_url), 'data-gallery-thumb')

        photo = ProductGallery.objects.create(product=self.other_product, image='store/products/shirt.png')
        response = self.client.get(other_url)
        self.assertContains(response, f'href="{photo.image.url}" data-gallery-main')
        self.assertNotContains(response, 'atlas-product-no-image')
        self.assertNotContains(response, 'data-gallery-thumb')

    def test_staff_can_upload_gallery_photo_from_product_edit_page(self):
        admin = get_user_model().objects.create(
            username='gallery-admin', email='gallery@example.com', is_staff=True, is_superuser=True,
        )
        self.client.force_login(admin)
        url = reverse('admin:store_product_change', args=[self.product.pk])
        self.assertContains(self.client.get(url), 'gallery_images-0-image')

        with Image.new('RGB', (32, 24), 'blue') as image, BytesIO() as data:
            image.save(data, format='PNG')
            upload = SimpleUploadedFile('back.png', data.getvalue(), content_type='image/png')

        with TemporaryDirectory() as media_root, self.settings(MEDIA_ROOT=media_root):
            response = self.client.post(url, {
                'product_name': self.product.product_name, 'slug': self.product.slug,
                'price': self.product.price, 'stock': self.product.stock,
                'category': self.product.category_id, 'is_available': 'on',
                'gallery_images-TOTAL_FORMS': '1', 'gallery_images-INITIAL_FORMS': '0',
                'gallery_images-0-image': upload,
            })
            self.assertEqual(response.status_code, 302)
            photo = self.product.gallery_images.get()
            self.assertTrue(photo.image.storage.exists(photo.image.name))
            self.product.refresh_from_db()
            self.assertEqual(self.product.images.name, 'photos/products/jeans.png')
            self.assertContains(self.client.get(self.detail_url), f'href="{photo.image.url}" data-gallery-thumb')


class ProductReviewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        account = get_user_model()
        cls.buyer = account.objects.create(username='buyer', first_name='Ada', email='buyer@example.com')
        cls.other_buyer = account.objects.create(username='other', first_name='Lin', email='other@example.com')
        cls.moderator = account.objects.create(
            username='moderator', email='moderator@example.com', is_staff=True, is_superuser=True,
        )
        cls.category = Category.objects.create(name='Clothing', slug='clothing')
        cls.product = Product.objects.create(
            category=cls.category, product_name='Jeans', slug='jeans', price=20, stock=5,
        )
        cls.other_product = Product.objects.create(
            category=cls.category, product_name='Shirt', slug='shirt', price=10, stock=5,
        )
        cls.url = reverse('store:product_detail', args=[cls.product.slug])

    def _order(
        self, user, *, product=None, method='stripe', payment_status='Completed',
        status=Order.STATUS_CONFIRMED, placed=True, ordered=True,
    ):
        product = product or self.product
        order = Order.objects.create(user=user, status=status, is_ordered=placed, order_total=20, tax=0)
        order.payment = Payment.objects.create(
            user=user, payment_id=f'test-payment-{order.pk}', payment_method=method,
            status=payment_status, amount_paid=20,
        )
        order.save(update_fields=['payment'])
        OrderProduct.objects.create(
            order=order, user=user, product=product, product_name=product.product_name,
            quantity=1, product_price=product.price, ordered=ordered,
        )
        return order

    def test_guest_can_read_reviews_but_cannot_submit(self):
        self.assertContains(self.client.get(self.url), 'No reviews yet')
        response = self.client.post(self.url, {'rating': 5})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response['Location'].startswith(reverse('accounts:login')))
        self.assertIn('%23reviews', response['Location'])
        self.assertFalse(ProductReview.objects.exists())

    def test_only_a_qualifying_purchase_for_this_product_unlocks_reviews(self):
        self.client.force_login(self.buyer)
        self._order(self.other_buyer)
        self._order(self.buyer, product=self.other_product)
        self._order(self.buyer, placed=False)
        self._order(self.buyer, ordered=False)
        self._order(self.buyer, status=Order.STATUS_CANCELLED)
        self._order(self.buyer, status=Order.STATUS_STOCK_ISSUE)
        self._order(self.buyer, payment_status='Failed')
        cod_order = self._order(
            self.buyer, method='cash_on_delivery', payment_status='Pending', status=Order.STATUS_PENDING,
        )

        self.assertNotContains(self.client.get(self.url), 'Save review')
        self.assertEqual(self.client.post(self.url, {'rating': 5}).status_code, 403)
        self.assertFalse(ProductReview.objects.exists())

        cod_order.apply_status(Order.STATUS_DELIVERED)
        self.assertContains(self.client.get(self.url), 'Write a review')
        response = self.client.post(self.url, {'rating': 5}, follow=True)
        self.assertContains(response, 'Your review: Pending approval')
        self.assertNotContains(response, 'Verified purchase')
        review = ProductReview.objects.get()
        self.assertEqual((review.rating, review.status), (5, ProductReview.Status.PENDING))

    def test_paid_stripe_buyer_can_edit_one_review(self):
        self._order(self.buyer)
        self.client.force_login(self.buyer)
        response = self.client.post(self.url, {'rating': 3, 'comment': 'First review'})
        self.assertRedirects(response, f'{self.url}#reviews')
        review = ProductReview.objects.get()
        self.assertEqual((review.product, review.user, review.rating), (self.product, self.buyer, 3))

        detail = self.client.get(self.url)
        self.assertContains(detail, 'Edit your review')
        self.assertContains(detail, 'First review')
        ProductReview.objects.filter(pk=review.pk).update(status=ProductReview.Status.PUBLISHED)
        self.client.post(self.url, {'rating': 3, 'comment': 'First review'})
        review.refresh_from_db()
        self.assertEqual(review.status, ProductReview.Status.PUBLISHED)

        self.client.post(self.url, {'rating': 5, 'comment': 'Updated review'})
        review.refresh_from_db()
        self.assertEqual((review.rating, review.comment), (5, 'Updated review'))
        self.assertEqual(review.status, ProductReview.Status.PENDING)
        self.assertEqual(ProductReview.objects.count(), 1)
        self.client.logout()
        self.assertNotContains(self.client.get(self.url), 'Updated review')

    def test_invalid_ratings_and_long_comments_are_rejected(self):
        self._order(self.buyer)
        self.client.force_login(self.buyer)
        for rating in ('', '0', '-1', '2.5', '6'):
            with self.subTest(rating=rating):
                response = self.client.post(self.url, {'rating': rating, 'comment': 'Keep this text'})
                self.assertContains(response, 'Keep this text', status_code=400)
                self.assertTrue(response.context['review_form'].errors['rating'])
        response = self.client.post(self.url, {'rating': 4, 'comment': 'x' * 2001})
        self.assertEqual(response.status_code, 400)
        self.assertTrue(response.context['review_form'].errors['comment'])
        self.assertFalse(ProductReview.objects.exists())

    def test_rating_average_and_count_are_consistent_across_storefront(self):
        for user, rating in ((self.buyer, 4), (self.other_buyer, 5)):
            self._order(user)
            self.client.force_login(user)
            self.client.post(self.url, {'rating': rating})
        ProductReview.objects.update(status=ProductReview.Status.PUBLISHED)
        for status in (ProductReview.Status.PENDING, ProductReview.Status.REJECTED):
            user = get_user_model().objects.create(username=status, email=f'{status}@example.com')
            ProductReview.objects.create(product=self.product, user=user, rating=1, status=status)
        self.client.logout()

        detail = self.client.get(self.url)
        self.assertEqual(detail.context['product'].average_rating, 4.5)
        self.assertEqual(detail.context['product'].review_count, 2)
        self.assertContains(detail, 'width: 90%')
        self.assertContains(detail, 'Verified purchase', count=2)
        for url in (
            self.url, reverse('home'), reverse('store:store'),
            reverse('category:detail', args=[self.category.slug]),
        ):
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertContains(response, '4.5 out of 5 stars')
                self.assertContains(response, '(2 reviews)')
        self.assertContains(
            self.client.get(reverse('store:product_detail', args=[self.other_product.slug])),
            'No reviews yet',
        )

    def test_staff_can_publish_and_reject_reviews(self):
        review = ProductReview.objects.create(
            product=self.product, user=self.buyer, rating=1, comment='Verified buyer feedback',
        )
        self._order(self.buyer)
        url = reverse('admin:store_productreview_change', args=[review.pk])
        payload = {'review_version': review.updated_at.isoformat(), 'status': ProductReview.Status.PUBLISHED}
        self.client.force_login(self.buyer)
        self.assertEqual(self.client.post(url, payload).status_code, 302)
        self.assertEqual(ProductReview.objects.get(pk=review.pk).status, ProductReview.Status.PENDING)

        self.client.force_login(self.moderator)
        moderation_page = self.client.get(url)
        self.assertContains(moderation_page, 'Verified buyer feedback')
        self.assertContains(moderation_page, f'value="{payload["review_version"]}"')
        response = self.client.post(url, {**payload, 'comment': 'Do not change the review'})
        self.assertEqual(response.status_code, 302)
        review.refresh_from_db()
        self.assertEqual(review.status, ProductReview.Status.PUBLISHED)
        self.assertEqual(review.comment, 'Verified buyer feedback')
        self.assertContains(self.client.get(self.url), 'Verified buyer feedback')
        self.assertContains(self.client.get(self.url), '(1 review)')

        response = self.client.post(url, {**payload, 'status': ProductReview.Status.REJECTED})
        self.assertEqual(response.status_code, 302)
        public_page = self.client.get(self.url)
        self.assertNotContains(public_page, 'Verified buyer feedback')
        self.assertContains(public_page, 'No reviews yet')

        self.client.force_login(self.buyer)
        self.assertContains(self.client.get(self.url), 'Your review: Rejected')
        self.client.post(self.url, {'rating': 1, 'comment': 'Edited feedback'})
        review.refresh_from_db()
        self.assertEqual(review.status, ProductReview.Status.PENDING)

    def test_stale_moderation_form_cannot_publish_new_text(self):
        self._order(self.buyer)
        review = ProductReview.objects.create(product=self.product, user=self.buyer, rating=3)
        version_before_edit = review.updated_at.isoformat()
        self.client.force_login(self.buyer)
        self.client.post(self.url, {'rating': 2, 'comment': 'New feedback to moderate'})

        self.client.force_login(self.moderator)
        url = reverse('admin:store_productreview_change', args=[review.pk])
        response = self.client.post(
            url, {'status': ProductReview.Status.PUBLISHED, 'review_version': version_before_edit},
        )
        self.assertContains(response, 'The buyer edited this review.')
        self.assertContains(response, 'New feedback to moderate')
        review.refresh_from_db()
        self.assertEqual(review.status, ProductReview.Status.PENDING)

    def test_database_enforces_rating_range_and_one_review_per_buyer(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProductReview.objects.create(product=self.product, user=self.buyer, rating=0)
        ProductReview.objects.create(product=self.product, user=self.buyer, rating=4)
        with self.assertRaises(IntegrityError), transaction.atomic():
            ProductReview.objects.create(product=self.product, user=self.buyer, rating=5)


class SeedReviewsTests(TestCase):
    @override_settings(DEBUG=True)
    def test_seed_creates_labeled_samples_without_changing_sales_or_resetting_moderation(self):
        category = Category.objects.create(name='Clothing', slug='clothing')
        product = Product.objects.create(
            category=category, product_name='ATX Jeans', slug='atx-jeans', price=20, stock=5,
        )
        call_command('seed_reviews', stdout=StringIO())
        self.assertEqual(ProductReview.objects.filter(product=product, is_demo=True).count(), 4)
        review = product.reviews.get(status=ProductReview.Status.PENDING)
        review.status = ProductReview.Status.PUBLISHED
        review.save(update_fields=['status'])

        call_command('seed_reviews', stdout=StringIO())
        review.refresh_from_db()
        self.assertEqual(review.status, ProductReview.Status.PUBLISHED)
        self.assertEqual(ProductReview.objects.count(), 4)
        self.assertFalse(Order.objects.exists())
        product.refresh_from_db()
        self.assertEqual(product.stock, 5)
        self.assertFalse(get_user_model().objects.filter(is_active=True).exists())

        response = self.client.get(reverse('store:product_detail', args=[product.slug]))
        self.assertContains(response, 'Sample review', count=3)
        self.assertNotContains(response, 'Verified purchase')

    @override_settings(DEBUG=False)
    def test_seed_is_disabled_outside_development(self):
        with self.assertRaisesMessage(CommandError, 'Sample reviews can only be seeded in development.'):
            call_command('seed_reviews', stdout=StringIO())


class LoadProductsTests(TestCase):
    @override_settings(DEBUG=True)
    def test_load_seeds_an_empty_catalog_without_resetting_stock_or_recopying_images(self):
        with TemporaryDirectory() as media_root, self.settings(MEDIA_ROOT=media_root):
            call_command('load_products', stdout=StringIO())
            sample = Product.objects.get(slug='atx-jeans')
            self.assertEqual(sample.category.slug, 'jeans')
            self.assertEqual(sample.color_list, ['Indigo', 'Black'])
            self.assertTrue(sample.images.storage.exists(sample.images.name))
            image_name = sample.images.name
            image_files = set(sample.images.storage.listdir('photos/products')[1])
            self.assertEqual(len(image_files), Product.objects.count())
            Product.objects.filter(pk=sample.pk).update(stock=1, price=81, is_available=False)

            call_command('load_products', stdout=StringIO())

            sample.refresh_from_db()
            self.assertEqual((sample.stock, sample.price, sample.is_available), (1, 81, False))
            self.assertEqual(sample.images.name, image_name)
            self.assertEqual(set(sample.images.storage.listdir('photos/products')[1]), image_files)

    @override_settings(DEBUG=False)
    def test_loader_is_disabled_outside_development(self):
        with self.assertRaisesMessage(CommandError, 'Sample products can only be loaded in development.'):
            call_command('load_products', stdout=StringIO())
