from django.shortcuts import render

from atlasshop.banners import get_hero_banner_static_paths
from store.models import Product


def home(request):
    products = (
        Product.objects.filter(is_available=True).with_review_stats()
        .select_related('category')
        .order_by('-created_date')[:8]
    )
    hero_banners = get_hero_banner_static_paths()
    return render(
        request,
        'home.html',
        {
            'products': products,
            'product_count': Product.objects.filter(is_available=True).count(),
            'hero_banners': hero_banners,
        },
    )


