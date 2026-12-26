from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, render

from store.models import Product

from .models import Category


def store(request):
    categories = Category.objects.all()
    query = request.GET.get('q', '').strip()
    if query:
        categories = categories.filter(name__icontains=query)
    return render(
        request,
        'category/store.html',
        {
            'categories': categories,
            'page_title': 'Store',
            'search_query': query,
        },
    )


def category_detail(request, slug):
    category = get_object_or_404(Category, slug=slug)
    product_queryset = (
        Product.objects.filter(category=category, is_available=True).with_review_stats()
        .select_related('category')
        .order_by('product_name')
    )
    paginator = Paginator(product_queryset, 9)
    page = paginator.get_page(request.GET.get('page'))

    return render(
        request,
        'category/category_detail.html',
        {
            'category': category,
            'products': page,
            'product_count': paginator.count,
            'page_title': category.name,
        },
    )