from tempfile import TemporaryDirectory

from django.test import TestCase
from django.urls import reverse


class HomePageTests(TestCase):
    def test_homepage_omits_the_carousel_when_no_banner_assets_exist(self):
        with TemporaryDirectory() as base_dir, self.settings(BASE_DIR=base_dir):
            response = self.client.get(reverse('home'))

        self.assertContains(response, 'Popular products')
        self.assertNotContains(response, 'atlasHeroCarousel')
        self.assertNotContains(response, 'images/banners/1.jpg')
